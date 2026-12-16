# karlstack

My working setup for [Claude Code](https://claude.com/claude-code): one engineering workflow, one short set of rules, a few skills, and a way to keep them current without losing my changes.

Skill packs are easy to collect and hard to combine. Two packs that each want to own planning, review and merging give an agent contradictory instructions. karlstack picks one workflow, writes down how every conflict is settled, and keeps the rest small.

- **One workflow.** [pstack](https://github.com/cursor/plugins/tree/main/harness/pstack) runs all engineering work. Nothing else competes with it.
- **The repo wins.** Where a project sets its own branch names, architecture, tests or PR format, the project's rules apply.
- **Autonomy with limits.** Agents commit, open PRs and merge their own verified work. They stop before production, data deletion, shared history and customers.
- **No silent updates.** Upstream projects are pinned to a commit I have reviewed. I get a notice when they move, and nothing changes until I say so.

## Install

You need Claude Code, Python 3.9 or newer, and git. macOS and Linux.

```bash
git clone https://github.com/Karl-Michaud/karlstack.git ~/karlstack
cd ~/karlstack
python3 bin/stack.py install --dry-run   # see what would change
python3 bin/stack.py install
```

Restart Claude Code afterwards. The installer links the rules and skills into `~/.claude`, adds one session-start hook, and installs pstack if it is missing. Anything it replaces is moved to `~/.claude/backups/` first. `python3 bin/stack.py uninstall` removes the links and the hook.

> **Read [the rules](rules/CLAUDE.md) before you install.** They let an agent push branches and merge its own pull requests without asking. That is right for my repos and may not be right for yours.

## What is inside

| Part | What it does |
|---|---|
| [`rules/CLAUDE.md`](rules/CLAUDE.md) | Coding principles, and how pstack behaves where it meets a repo's own rules |
| [`rules/pstack-models.md`](rules/pstack-models.md) | Which model and effort level each pstack role uses |
| [`rules/private.example.md`](rules/private.example.md) | Template for rules that stay on your machine |
| [`upstreams.json`](upstreams.json) | Every project this builds on, pinned to its reviewed commit |
| [`bin/stack.py`](bin/stack.py) | Installer and update checker, standard library only |

### Skills

| Skill | Use it to | Starts |
|---|---|---|
| [`grill-me`](skills/grill-me/SKILL.md) | Get interviewed about a plan until its weak points are settled | When you type it |
| [`handoff`](skills/handoff/SKILL.md) | Write up a session so a fresh agent can continue it | When you type it |
| [`keep-awake`](skills/keep-awake/SKILL.md) | Stop a Mac sleeping during a long run | When you ask |
| [`stack-update`](skills/stack-update/SKILL.md) | Review upstream changes and carry over the useful ones | When you agree to an update |

## How decisions are settled

pstack is the default. These are the places where I limit it or add to it:

| Topic | Rule |
|---|---|
| Merging | Agents merge their own PRs once a separate agent has run the change and checks are green. Production needs approval. |
| Deploys | Staging is free. Production needs approval, and so does anything staging shares with it. |
| Review | Every PR gets a bug check of the full diff. Login, payment, database, deletion and security changes also get a multi-model review. |
| Scope | Related problems are fixed in their own PRs. Unrelated ones are reported. |
| Architecture | Layers and boundaries a repo asks for are kept. |
| Tests | A repo's test and coverage bar always applies. |

When instructions disagree, this is the order, strongest first:

1. What you say in the session
2. The repo's `CLAUDE.md` and skills, recorded memory, and `~/.claude/rules/private.md`
3. `rules/CLAUDE.md`
4. pstack's defaults

## Staying up to date

Once a day, a background check compares each upstream with its reviewed commit. If one has moved, the next session says so and offers to run `stack-update`, which reads the changes, flags anything that conflicts with these rules, and waits for an answer before applying a conflict.

```bash
python3 bin/stack.py check           # has anything moved?
python3 bin/stack.py diff pstack     # what changed since the last review
```

My changes survive updates because they never live inside someone else's files:

- **pstack** is installed unmodified, and customized only through `rules/`.
- **Adapted skills** are copies in this repo. Upstream changes are merged by hand.

## Make it yours

Fork it, then edit `rules/CLAUDE.md`. Put project names, permissions and exceptions in `~/.claude/rules/private.md`, which the installer creates once and never overwrites.

The installed files are links into your clone, so whatever branch is checked out there is live. Make larger changes in a separate worktree.

```bash
python3 -m unittest discover tests
```

## Credits

- [pstack](https://github.com/cursor/plugins/tree/main/harness/pstack) by Lauren Tan (poteto), the workflow everything here is built around
- [skills](https://github.com/mattpocock/skills) by Matt Pocock, the source of `grill-me` and `handoff`
- [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills), the basis of the coding principles

[`THIRD_PARTY.md`](THIRD_PARTY.md) lists what was adapted and how. karlstack is not affiliated with any of these projects.

## License

[MIT](LICENSE)
