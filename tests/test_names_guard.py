import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import check_names  # noqa: E402

NAME = "zorblax"  # made up: no real name appears in this repository


class CheckNames(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        self.map = Path(self.tmp.name) / "names-map.txt"
        self.map.write_text(NAME + "=>project-x\n", encoding="utf-8")

    def add(self, name, content):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        subprocess.run(["git", "add", name], cwd=self.repo, check=True)

    def run_guard(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = check_names.main(argv)
        return code, out.getvalue(), err.getvalue()

    def guard(self):
        return self.run_guard(["--repo", str(self.repo), "--map", str(self.map)])

    def test_a_clean_repository_passes(self):
        self.add("a.txt", b"nothing to see\n")
        code, out, _ = self.guard()
        self.assertEqual(code, 0)
        self.assertIn("clean", out)

    def test_a_name_in_a_file_is_reported_by_path_and_line_without_the_name_or_the_text(self):
        self.add("src/a.txt", b"first\nA ZORBLAX here\n")
        code, out, _ = self.guard()
        self.assertEqual(code, 1)
        self.assertIn("src/a.txt:2", out)
        self.assertNotIn(NAME, out.lower())
        self.assertNotIn("here", out)

    def test_a_name_in_a_file_name_is_masked(self):
        self.add("docs/zorblax-notes.md", b"nothing\n")
        code, out, _ = self.guard()
        self.assertEqual(code, 1)
        self.assertIn("docs/***-notes.md (file name)", out)
        self.assertNotIn(NAME, out.lower())

    def test_a_binary_file_is_not_read(self):
        self.add("b.bin", b"\0" + NAME.encode())
        self.assertEqual(self.guard()[0], 0)

    def test_a_missing_map_skips_the_check(self):
        self.add("a.txt", NAME.encode())
        code, out, _ = self.run_guard(["--repo", str(self.repo), "--map", str(self.map.with_name("absent.txt"))])
        self.assertEqual(code, 0)
        self.assertIn("skipped", out)

    def test_names_that_are_too_short_are_ignored(self):
        self.map.write_text("ab=>x\n# a comment\nno arrow here\n", encoding="utf-8")
        self.add("a.txt", b"ab ab ab\n")
        code, out, _ = self.guard()
        self.assertEqual(code, 0)
        self.assertIn("skipped", out)

    def test_doubled_backslashes_in_the_map_match_single_ones(self):
        self.map.write_text("D:\\\\Zork\\\\=>D:\\\\projects\\\\\n", encoding="utf-8")
        self.add("a.txt", b"see D:\\Zork\\bin here\n")
        code, out, _ = self.guard()
        self.assertEqual(code, 1)
        self.assertIn("a.txt:1", out)

    def test_the_map_is_found_through_the_environment(self):
        self.add("a.txt", NAME.encode())
        with mock.patch.dict(os.environ, {check_names.ENV: str(self.map)}):
            code, _, _ = self.run_guard(["--repo", str(self.repo)])
        self.assertEqual(code, 1)

    def test_a_folder_that_is_not_a_repository_exits_2(self):
        plain = Path(self.tmp.name) / "plain"
        plain.mkdir()
        code, _, err = self.run_guard(["--repo", str(plain), "--map", str(self.map)])
        self.assertEqual(code, 2)
        self.assertIn("git ls-files failed", err)


if __name__ == "__main__":
    unittest.main()
