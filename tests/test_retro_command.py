"""Guards for DEC-057: /retro only proposes, and commands that write files do not run as the orchestrator."""
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


class RetroCommandTest(unittest.TestCase):
    def test_orchestrator_is_the_default_agent(self) -> None:
        self.assertEqual(json.loads(read("opencode.json"))["default_agent"], "orchestrator")

    def test_commands_that_write_files_run_as_build(self) -> None:
        for name in ("first-run", "handoff", "retro"):
            with self.subTest(command=name):
                frontmatter = read(f"commands/{name}.md").split("---")[1]
                self.assertIn("agent: build", frontmatter)

    def test_retro_proposes_and_keeps_the_public_repo_clean(self) -> None:
        text = read("commands/retro.md")
        for fragment in ("Propose only", "review-feedback.md", "generatedDir", "no project, company or person names"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_readme_lists_retro(self) -> None:
        self.assertIn("| `/retro`", read("README.md"))


if __name__ == "__main__":
    unittest.main()
