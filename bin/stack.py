#!/usr/bin/env python3
"""karlstack: install the rules and skills, and watch the projects they come from.

  stack.py install [--dry-run]   link everything into ~/.claude (backs up what it replaces)
  stack.py uninstall             remove the links and the hook
  stack.py check                 ask GitHub whether any upstream moved since it was reviewed
  stack.py diff NAME             show what changed upstream since the reviewed commit
  stack.py accept NAME SHA       record SHA as reviewed, once its changes are dealt with
  stack.py hook                  SessionStart hook: print a notice if updates are waiting

Nothing here updates a skill or plugin by itself.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
CACHE = CLAUDE / "cache" / "karlstack.json"
DAY = 24 * 3600


def links():
    """Every (source in this repo, destination in ~/.claude) pair."""
    pairs = [
        (ROOT / "rules" / "CLAUDE.md", CLAUDE / "CLAUDE.md"),
        (ROOT / "rules" / "pstack-models.md", CLAUDE / "rules" / "pstack-models.md"),
    ]
    for skill in sorted((ROOT / "skills").iterdir()):
        if (skill / "SKILL.md").exists():
            pairs.append((skill, CLAUDE / "skills" / skill.name))
    return pairs


def read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# --- install -----------------------------------------------------------------

def is_ours(hook):
    return "stack.py" in hook.get("command", "") and hook["command"].endswith(" hook")


def without_hook(settings):
    """Settings with our SessionStart hook removed and everything else untouched."""
    groups = settings.get("hooks", {}).get("SessionStart", [])
    if not any(is_ours(h) for g in groups for h in g.get("hooks", [])):
        return settings
    kept = [{**g, "hooks": [h for h in g["hooks"] if not is_ours(h)]} for g in groups]
    kept = [g for g in kept if g["hooks"]]
    hooks = {**settings["hooks"], "SessionStart": kept}
    if not kept:
        del hooks["SessionStart"]
    out = {**settings, "hooks": hooks}
    if not hooks:
        del out["hooks"]
    return out


def with_hook(settings):
    settings = without_hook(settings)
    entry = {
        "matcher": "startup",
        "hooks": [{"type": "command", "command": f'python3 "{ROOT}/bin/stack.py" hook', "timeout": 5}],
    }
    hooks = dict(settings.get("hooks", {}))
    hooks["SessionStart"] = hooks.get("SessionStart", []) + [entry]
    return {**settings, "hooks": hooks}


def install(dry_run=False):
    backup = CLAUDE / "backups" / f"karlstack-{time.strftime('%Y%m%d-%H%M%S')}"
    say = (lambda text: print(f"would {text}")) if dry_run else print

    def keep(path):
        if not dry_run:
            target = backup / path.relative_to(CLAUDE)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(path, target) if path != CLAUDE / "settings.json" else shutil.copy2(path, target)

    for source, dest in links():
        if dest.is_symlink() and dest.resolve() == source.resolve():
            continue
        if dest.is_symlink() or dest.exists():
            say(f"back up {dest}")
            keep(dest)
        say(f"link {dest} -> {source}")
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.symlink_to(source)

    private = CLAUDE / "rules" / "private.md"
    if not private.exists():
        say(f"create {private}")
        if not dry_run:
            private.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "rules" / "private.example.md", private)

    path = CLAUDE / "settings.json"
    settings = read_json(path, {})
    updated = with_hook(settings)
    if updated != settings:
        say(f"add the update-check hook to {path}")
        if path.exists():
            keep(path)
        if not dry_run:
            write_json(path, updated)

    for upstream in plugins():
        if installed_commit(upstream["plugin"]):
            continue
        say(f"install the plugin {upstream['plugin']}")
        if not dry_run:
            subprocess.run(["claude", "plugin", "marketplace", "add", upstream["repo"]], check=True)
            subprocess.run(["claude", "plugin", "install", upstream["plugin"]], check=True)
    if backup.exists():
        print(f"backup: {backup}")


def uninstall():
    for source, dest in links():
        if dest.is_symlink() and dest.resolve() == source.resolve():
            dest.unlink()
            print(f"removed {dest}")
    path = CLAUDE / "settings.json"
    settings = read_json(path, {})
    if without_hook(settings) != settings:
        write_json(path, without_hook(settings))
        print(f"removed the hook from {path}")
    print(f"left in place: plugins, private.md, and {CLAUDE / 'backups'}")


# --- upstreams ---------------------------------------------------------------

def upstreams():
    return read_json(ROOT / "upstreams.json", {})["upstreams"]


def plugins():
    return [u for u in upstreams() if u["kind"] == "plugin"]


def find(name):
    for upstream in upstreams():
        if upstream["name"] == name:
            return upstream
    sys.exit(f"unknown upstream {name!r}. Known: {', '.join(u['name'] for u in upstreams())}")


def github(path):
    """GET from the GitHub API, through gh when it is there (private rate limit), else anonymously."""
    if shutil.which("gh"):
        done = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=30)
        if done.returncode == 0:
            return json.loads(done.stdout)
    request = urllib.request.Request(f"https://api.github.com/{path}", headers={"User-Agent": "agent-stack"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def latest_commit(upstream, at=None):
    """The newest commit that touched the upstream's path, as of `at` (default: its main branch)."""
    ref = f"&sha={at}" if at else ""
    return github(f"repos/{upstream['repo']}/commits?path={upstream['path']}&per_page=1{ref}")[0]["sha"]


def installed_commit(plugin):
    data = read_json(CLAUDE / "plugins" / "installed_plugins.json", {"plugins": {}})
    entries = data["plugins"].get(plugin) or [{}]
    return entries[0].get("gitCommitSha")


def find_updates():
    """Names of upstreams whose latest commit is not the reviewed one, with a short reason."""
    found = {}
    for upstream in upstreams():
        if latest_commit(upstream) != upstream["reviewed"]:
            found[upstream["name"]] = "new version upstream"
        if upstream["kind"] == "plugin":
            commit = installed_commit(upstream["plugin"])
            if commit and latest_commit(upstream, commit) != upstream["reviewed"]:
                found[upstream["name"]] = "installed version was never reviewed"
    return found


def check():
    found = find_updates()
    write_json(CACHE, {**read_json(CACHE, {}), "checked": time.time(), "updates": found})
    for name, reason in found.items():
        print(f"{name}: {reason}")
    if not found:
        print("everything matches its reviewed version")


def diff(name):
    upstream = find(name)
    new = latest_commit(upstream)
    if new == upstream["reviewed"]:
        print(f"{name} is up to date")
        return
    work = CLAUDE / "cache" / "karlstack-upstream" / upstream["repo"].replace("/", "__")
    if not work.exists():
        work.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://github.com/{upstream['repo']}"
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", url, str(work)], check=True)
    git = ["git", "-C", str(work)]
    subprocess.run([*git, "fetch", "-q", "origin", upstream["reviewed"], new], check=True)
    span = f"{upstream['reviewed']}..{new}"
    print(f"# {name}: {span}\n# our copy: {upstream['local'] or 'unmodified plugin, customized only through rules/'}\n", flush=True)
    for command in (["log", "--oneline", span], ["diff", "--stat", span], ["diff", span]):
        subprocess.run([*git, "--no-pager", *command, "--", upstream["path"]], check=True)
        print(flush=True)
    print(f"# after review: stack.py accept {name} {new}")


def accept(name, sha):
    upstream = find(name)
    if upstream["kind"] == "plugin":
        commit = installed_commit(upstream["plugin"])
        actual = latest_commit(upstream, commit) if commit else None
        if actual != sha:
            sys.exit(f"the installed {name} is at {actual}, not {sha}. Update the plugin first, or review what is installed.")
    data = read_json(ROOT / "upstreams.json", {})
    for entry in data["upstreams"]:
        if entry["name"] == name:
            entry["reviewed"] = sha
    write_json(ROOT / "upstreams.json", data)
    cache = read_json(CACHE, {})
    cache.get("updates", {}).pop(name, None)
    write_json(CACHE, cache)
    print(f"{name} reviewed at {sha}")


def hook():
    """Runs at session start, so it never waits for the network and never fails the session."""
    cache = read_json(CACHE, {})
    now = time.time()
    if now - cache.get("checked", 0) > DAY and now - cache.get("started", 0) > 3600:
        write_json(CACHE, {**cache, "started": now})
        subprocess.Popen(
            [sys.executable, __file__, "check"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
        )
    updates = cache.get("updates")
    if updates and now - cache.get("notified", 0) > DAY:
        write_json(CACHE, {**read_json(CACHE, {}), "notified": now})
        listed = "; ".join(f"{name} ({reason})" for name, reason in updates.items())
        print(
            f"karlstack updates are waiting: {listed}. Mention this to the user in one line and offer "
            "the stack-update skill. Do not update anything unless they say yes."
        )


def main(argv):
    commands = {"install": install, "uninstall": uninstall, "check": check, "diff": diff, "accept": accept, "hook": hook}
    if not argv or argv[0] not in commands:
        sys.exit(__doc__)
    name, args = argv[0], argv[1:]
    if name == "install":
        return install(dry_run="--dry-run" in args)
    if len(args) != {"diff": 1, "accept": 2}.get(name, 0):
        sys.exit(__doc__)
    commands[name](*args)


if __name__ == "__main__":
    main(sys.argv[1:])
