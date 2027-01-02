"""DEC-064: merging a pushed branch does not count against the limit, and a merge keeps git's message."""
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from execution.verification import hook
from execution.verification.checks import diff_size

HOOK = Path(__file__).resolve().parents[1] / "execution" / "verification" / "hook.py"


class AlignmentTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        # Never the developer's own hooks: `git init` copies the installed ones into a new repository.
        self.hooks = self.repo / ".test-hooks"
        self.hooks.mkdir()
        self.git("init", "-q", "-b", "main")
        self.commit("a.txt", "start\n")
        self.git("switch", "-q", "--create", "feature")
        self.commit("mine.txt", "one\ntwo\n")
        self.git("switch", "-q", "--create", "other", "main")
        self.commit("theirs.txt", "".join(f"line {n}\n" for n in range(9)))
        self.commit("a.txt", "theirs\n")
        self.git("switch", "-q", "feature")

    def git(self, *args: str, check: bool = True) -> str:
        identity = ["-c", f"core.hooksPath={self.hooks.as_posix()}", "-c", "user.name=t", "-c", "user.email=t@localhost", "-c", "core.autocrlf=false"]
        done = subprocess.run(["git", *identity, *args], cwd=self.repo, capture_output=True, text=True, check=check)
        return done.stdout

    def commit(self, name: str, text: str) -> None:
        (self.repo / name).write_text(text, encoding="utf-8", newline="\n")
        self.git("add", name)
        self.git("commit", "-q", "-m", "chore: x")

    def lines(self, notes=None) -> int:
        return diff_size.measure(self.git("rev-parse", "HEAD").strip(), "main", run_git=self.git_list,
                                 branch="feature", notes=notes)

    def git_list(self, args: list) -> str:
        return self.git(*args)

    def test_a_pushed_branch_does_not_count_and_is_named(self) -> None:
        self.git("update-ref", "refs/remotes/origin/other", "other")
        self.git("merge", "-q", "--no-edit", "other")
        notes = []
        self.assertEqual(self.lines(notes), 2)
        self.assertIn("origin/other", notes[0])

    def test_a_local_only_branch_and_the_own_remote_branch_count(self) -> None:
        self.git("merge", "-q", "--no-edit", "other")
        self.assertEqual(self.lines(), 13)
        self.git("update-ref", "refs/remotes/origin/feature", "other")
        self.assertEqual(self.lines(), 13)

    def test_conflict_resolution_lines_count(self) -> None:
        self.commit("a.txt", "mine\n")
        self.git("update-ref", "refs/remotes/origin/other", "other")
        self.git("merge", "-q", "other", check=False)
        self.commit("a.txt", "both\n")
        self.assertEqual(self.lines(), 3)  # the two own lines and the resolved one

    def test_a_real_merge_passes_the_commit_hook_of_this_checkout(self) -> None:
        script = self.hooks / "commit-msg"
        script.write_text(f'#!/bin/sh\nexec "{Path(sys.executable).as_posix()}" "{HOOK.as_posix()}" commit-msg "$1"\n',
                          encoding="utf-8", newline="\n")
        script.chmod(0o755)
        self.git("merge", "-q", "--no-edit", "other")
        self.assertIn("Merge branch", self.git("log", "-1", "--format=%s"))
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("commit", "-q", "--allow-empty", "-m", "Merge without a merge")

    def test_a_merge_keeps_the_message_of_git(self) -> None:
        message = self.repo / "MSG"
        message.write_text("Merge branch 'dev' into feature\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(hook.commit_msg(str(message)), 1)
        (self.repo / "MERGE_HEAD").write_text("x\n", encoding="utf-8")
        self.assertEqual(hook.commit_msg(str(message)), 0)


if __name__ == "__main__":
    unittest.main()
