import contextlib
import importlib.util
import io
import json
import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
PSTACK = {"plugins": {"pstack@cursor-plugins": [{"gitCommitSha": "installed"}]}}


class StackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.claude = Path(self.tmp.name).resolve()
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.claude)}):
            spec = importlib.util.spec_from_file_location("stack", ROOT / "bin" / "stack.py")
            self.stack = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.stack)
        self.write("plugins/installed_plugins.json", json.dumps(PSTACK))

    def write(self, name, text):
        path = self.claude / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def run_quiet(self, function, *args, **kwargs):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            function(*args, **kwargs)
        return out.getvalue()

    def settings(self):
        return json.loads((self.claude / "settings.json").read_text())

    def test_install_backs_up_what_it_replaces_and_keeps_other_settings(self):
        self.write("CLAUDE.md", "my old rules")
        other = {"matcher": "startup", "hooks": [{"type": "command", "command": "echo hi"}]}
        self.write("settings.json", json.dumps({"model": "opus", "hooks": {"SessionStart": [other]}}))
        self.run_quiet(self.stack.install)
        self.assertEqual((self.claude / "CLAUDE.md").resolve(), ROOT / "rules" / "CLAUDE.md")
        self.assertEqual([p.read_text() for p in self.claude.glob("backups/*/CLAUDE.md")], ["my old rules"])
        self.assertEqual(self.settings()["model"], "opus")
        self.assertEqual(self.settings()["hooks"]["SessionStart"][0], other)
        self.assertEqual(len(self.settings()["hooks"]["SessionStart"]), 2)

    def test_second_install_changes_nothing(self):
        self.run_quiet(self.stack.install)
        self.assertEqual(self.run_quiet(self.stack.install), "")

    def test_install_never_overwrites_private_rules(self):
        private = self.write("rules/private.md", "secret")
        self.run_quiet(self.stack.install)
        self.assertEqual(private.read_text(), "secret")
        self.assertFalse(private.is_symlink())

    def test_dry_run_writes_nothing(self):
        before = sorted(self.claude.rglob("*"))
        self.assertIn("would link", self.run_quiet(self.stack.install, dry_run=True))
        self.assertEqual(sorted(self.claude.rglob("*")), before)

    def test_uninstall_restores_settings_and_leaves_foreign_files(self):
        self.write("settings.json", json.dumps({"model": "opus"}))
        self.run_quiet(self.stack.install)
        mine = self.claude / "skills" / "handoff"
        mine.unlink()
        mine.mkdir()
        self.run_quiet(self.stack.uninstall)
        self.assertEqual(self.settings(), {"model": "opus"})
        self.assertFalse((self.claude / "CLAUDE.md").exists())
        self.assertTrue(mine.is_dir())

    def latest(self, moved=(), installed_moved=False):
        def fake(upstream, at=None):
            changed = installed_moved if at else upstream["name"] in moved
            return "new" if changed else upstream["reviewed"]
        return mock.patch.object(self.stack, "latest_commit", fake)

    def test_check_reports_only_what_moved(self):
        with self.latest():
            self.assertEqual(self.stack.find_updates(), {})
        with self.latest(moved=["handoff"]):
            self.assertEqual(list(self.stack.find_updates()), ["handoff"])

    def test_check_reports_a_plugin_that_updated_without_review(self):
        with self.latest(installed_moved=True):
            self.assertEqual(self.stack.find_updates(), {"pstack": "installed version was never reviewed"})

    def test_accept_refuses_a_plugin_version_that_is_not_installed(self):
        with self.latest(), mock.patch.object(self.stack, "write_json") as write:
            with self.assertRaises(SystemExit):
                self.stack.accept("pstack", "something-else")
            write.assert_not_called()

    def test_hook_is_silent_without_updates_and_notifies_once_a_day(self):
        now = time.time()
        with mock.patch.object(self.stack.subprocess, "Popen") as popen:
            self.stack.write_json(self.stack.CACHE, {"checked": now, "updates": {}})
            self.assertEqual(self.run_quiet(self.stack.hook), "")
            self.stack.write_json(self.stack.CACHE, {"checked": now, "updates": {"pstack": "new version upstream"}})
            self.assertIn("pstack", self.run_quiet(self.stack.hook))
            self.assertEqual(self.run_quiet(self.stack.hook), "")
            popen.assert_not_called()

    def test_hook_refreshes_a_stale_cache_in_the_background(self):
        with mock.patch.object(self.stack.subprocess, "Popen") as popen:
            self.run_quiet(self.stack.hook)
            self.run_quiet(self.stack.hook)
            popen.assert_called_once()


class ContentTest(unittest.TestCase):
    def test_every_skill_is_named_after_its_folder_and_described(self):
        for path in (ROOT / "skills").glob("*/SKILL.md"):
            head = path.read_text().split("---")[1]
            self.assertIn(f"\nname: {path.parent.name}\n", head)
            self.assertRegex(head, r"\ndescription: \S")

    def test_upstreams_are_pinned_and_point_at_real_files(self):
        for upstream in json.loads((ROOT / "upstreams.json").read_text())["upstreams"]:
            self.assertRegex(upstream["reviewed"], r"^[0-9a-f]{40}$")
            if upstream["kind"] == "adapted":
                self.assertTrue((ROOT / upstream["local"]).is_file(), upstream["name"])

    def test_readme_links_resolve(self):
        for target in re.findall(r"\]\((?!https?:|#)([^)#]+)", (ROOT / "README.md").read_text()):
            self.assertTrue((ROOT / target).exists(), target)


if __name__ == "__main__":
    unittest.main()
