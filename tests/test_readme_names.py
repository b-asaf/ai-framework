"""Step 5.4: every agent, skill, command and script the README lists exists."""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
README = (REPO / "README.md").read_text(encoding="utf-8")


def stems(folder, pattern):
    return {path.stem for path in (REPO / folder).glob(pattern)}


class ReadmeNames(unittest.TestCase):
    def test_script_and_tool_paths_exist(self):
        for path in set(re.findall(r"\b((?:scripts|tools)/[\w-]+\.py)\b", README)):
            with self.subTest(path=path):
                self.assertTrue((REPO / path).is_file())

    def test_names_in_the_trigger_tables_exist(self):
        section = README.split("## Agent and skill trigger reference")[1].split("## Common problems")[0]
        known = stems("agents", "*.md") | {p.name for p in (REPO / "skills").iterdir()} | stems("commands", "*.md")
        for line in section.splitlines():
            if not line.startswith("| `"):
                continue
            for name in re.findall(r"`/?([a-z][a-z-]+)`", line.split("|")[1]):
                with self.subTest(name=name):
                    self.assertIn(name, known)


if __name__ == "__main__":
    unittest.main()
