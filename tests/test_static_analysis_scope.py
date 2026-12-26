"""Improvement item 3: an old finding in a touched file does not fail, a new one does."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "static-analysis.py"


def complex_function(name):
    body = "".join("    if x == %d:\n        return %d\n" % (i, i) for i in range(12))
    return "def %s(x):\n%s    return x\n\n\n" % (name, body)


class Scope(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.git("init", "-q", "-b", "main")
        self.write("app.py", complex_function("old"))
        (self.root / ".ai-framework.json").write_text(json.dumps({"diffBaseBranch": "main"}))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.git("checkout", "-q", "-b", "work")

    def git(self, *args):
        config = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=no-hooks"]
        subprocess.run(["git", *config, *args], cwd=self.root, check=True, capture_output=True)

    def write(self, name, text):
        (self.root / name).write_text(text, encoding="utf-8")

    def analyze(self, *args):
        done = subprocess.run(
            [sys.executable, str(SCRIPT), *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8"
        )
        return done.stdout

    def test_an_old_finding_is_context_and_passes(self):
        self.write("app.py", complex_function("old") + "def added():\n    return 1\n")
        out = self.analyze("app.py")
        self.assertIn("SCOPE: changed lines", out)
        self.assertIn("COMPLEXITY: OK", out)
        self.assertIn("CONTEXT: ", out)

    def test_a_new_finding_fails(self):
        self.write("app.py", complex_function("old") + complex_function("added"))
        self.assertIn("COMPLEXITY: FAIL", self.analyze("app.py"))

    def test_an_untracked_file_counts_in_full(self):
        self.write("new.py", complex_function("added"))
        self.assertIn("COMPLEXITY: FAIL", self.analyze("new.py"))

    def test_all_judges_the_whole_file(self):
        self.assertIn("COMPLEXITY: FAIL", self.analyze("--all", "app.py"))


if __name__ == "__main__":
    unittest.main()
