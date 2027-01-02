"""DEC-066: the closest level wins, and a personal file cannot loosen a repository's checks."""
import json
import tempfile
import unittest
from pathlib import Path

from execution.verification import settings


class SettingsLevelsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve() / "home"
        self.workspace = Path(folder.name).resolve() / "work"
        self.repo = self.workspace / "repo"
        for path in (self.home, self.repo):
            path.mkdir(parents=True)

    def write(self, folder: Path, data) -> None:
        text = data if isinstance(data, str) else json.dumps(data)
        (folder / ".ai-framework.json").write_text(text, encoding="utf-8")

    def load(self) -> dict:
        return settings.load(self.repo, self.home)[0]

    def test_the_closest_level_wins_key_by_key(self) -> None:
        self.write(self.workspace, {"maxDiffLines": 600, "xray": {"url": "https://x", "watches": ["a"]}})
        self.write(self.repo, {"xray": {"watches": []}, "test": "npm test"})
        self.assertEqual(self.load(), {"maxDiffLines": 600, "test": "npm test",
                                       "xray": {"url": "https://x", "watches": []}})

    def test_a_user_file_sets_preferences_only(self) -> None:
        self.write(self.home, {"maxDiffLines": 9999, "lint": "x", "workItem": {"autoState": False}})
        self.assertEqual(self.load(), {"workItem": {"autoState": False}})

    def test_a_project_file_cannot_set_repository_commands(self) -> None:
        self.write(self.workspace, {"test": "echo", "diffBaseBranch": "x"})
        self.assertEqual(self.load(), {})

    def test_an_unreadable_level_is_an_error(self) -> None:
        self.write(self.workspace, "{")
        with self.assertRaises(settings.SettingsError):
            self.load()

    def test_without_upper_files_the_repo_file_is_returned_as_it_is(self) -> None:
        self.write(self.repo, {"maxDiffLines": 500, "coverage": {"minChangedLines": 0}})
        self.assertEqual(self.load(), {"maxDiffLines": 500, "coverage": {"minChangedLines": 0}})


if __name__ == "__main__":
    unittest.main()
