"""DEC-041: in a folder that holds several repositories the orchestrator picks the repo and works there."""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def read(relative):
    return (REPO / relative).read_text(encoding="utf-8-sig")


class WorkspaceRepos(unittest.TestCase):
    def test_the_orchestrator_picks_the_repo_and_uses_workdir(self):
        text = read("agents/orchestrator.md")
        for fragment in ("## Workspace folder with several repositories", "Pick the repos before any branch",
                         "`workdir`", "Never use `cd` or `git -C`"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_the_developer_is_not_asked_to_create_branches(self):
        text = read("skills/repo-topology/references/cross-service-tasks.md")
        self.assertNotIn("Please run", text)
        self.assertIn("The orchestrator creates each branch itself", text)


if __name__ == "__main__":
    unittest.main()
