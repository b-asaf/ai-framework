"""Characterization tests for setup.py's link and verify steps (plan step 5.3)."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import setup


def can_symlink():
    with tempfile.TemporaryDirectory() as folder:
        try:
            (Path(folder) / "l").symlink_to(Path(folder) / "t")
            return True
        except OSError:
            return False


class Sandbox(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.repo, self.home = root / "repo", root / "home"
        (self.repo / "agents").mkdir(parents=True)
        self.home.mkdir()
        (self.repo / "AGENTS.md").write_text("rules")
        self.tool = self.home / ".tool"
        self.patch(REPO=self.repo, HOME=self.home, COPILOT_INTELLIJ=None, OPENCODE_DIR=self.tool,
                   CLAUDE_DIR=self.home / "a", CODEX_DIR=self.home / "b", GEMINI_DIR=self.home / "c")

    def patch(self, **values):
        for name, value in values.items():
            patcher = mock.patch.object(setup, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def links(self):
        return [(self.tool / "AGENTS.md", self.repo / "AGENTS.md", "file"),
                (self.tool / "agents", self.repo / "agents", "dir"),
                (self.tool / "gone.md", self.repo / "gone.md", "file")]

    def quiet(self, function, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = function(*args)
        return result, out.getvalue()


class ApplyLinks(Sandbox):
    def test_links_are_made_verified_and_a_missing_source_is_a_warning(self):
        (done, errors, warnings), out = self.quiet(setup.apply_links, self.links())
        self.assertEqual((done, errors), (2, []))
        self.assertEqual(warnings, ["source missing — skipped: gone.md"])
        self.assertEqual((self.tool / "AGENTS.md").read_text(), "rules")
        self.assertTrue((self.tool / "agents").is_dir())
        self.assertEqual(out.count("verified"), 2)

    def test_a_failed_link_is_an_error(self):
        self.patch(make_link=mock.Mock(side_effect=OSError("no")))
        (done, errors, _), _ = self.quiet(setup.apply_links, self.links()[:1])
        self.assertEqual(done, 0)
        self.assertIn("AGENTS.md: no", errors[0])

    def test_an_outdated_copy_is_a_warning(self):
        def copy_old(link, target, kind):
            link.parent.mkdir(parents=True, exist_ok=True)
            link.write_text("old")
        self.patch(make_link=copy_old, _copy_drift_found=[False])
        (_, errors, warnings), _ = self.quiet(setup.apply_links, self.links()[:1])
        self.assertEqual(errors, [])
        self.assertIn("copied file out of date", warnings[0])
        self.assertTrue(setup._copy_drift_found[0])


@unittest.skipUnless(can_symlink(), "no symlink privilege")
class CleanupStale(Sandbox):
    def test_only_stale_links_into_the_repo_are_removed(self):
        self.tool.mkdir()
        outside = self.home / "mine.md"
        outside.write_text("x")
        (self.repo / "old.md").write_text("x")
        for name, target in (("keep.md", self.repo / "AGENTS.md"), ("old.md", self.repo / "old.md"), ("mine.md", outside)):
            (self.tool / name).symlink_to(target)
        _, out = self.quiet(setup.cleanup_stale, [(self.tool / "keep.md", self.repo / "AGENTS.md", "file")])
        self.assertEqual(sorted(p.name for p in self.tool.iterdir()), ["keep.md", "mine.md"])
        self.assertIn("Removed 1 stale link(s)", out)


class VerifyOnly(Sandbox):
    def test_it_reports_links_and_writes_nothing(self):
        self.tool.mkdir()
        (self.tool / "AGENTS.md").write_text("old")
        self.patch(detect=lambda: {}, build_links=lambda det: self.links()[:2],
                   **{name: mock.Mock() for name in ("check_model_routing", "set_opencode_shell", "check_pr_provider",
                                                     "check_hooks", "check_graphify", "print_action_required")})
        _, out = self.quiet(setup.verify_only)
        self.assertIn("copy out of date: AGENTS.md", out)
        self.assertIn("missing: agents", out)
        self.assertEqual((self.tool / "AGENTS.md").read_text(), "old")


if __name__ == "__main__":
    unittest.main()
