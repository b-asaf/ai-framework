import unittest
from pathlib import Path
from unittest import mock

import setup

REPO = Path(__file__).resolve().parent.parent


class EntryPoints(unittest.TestCase):
    def links(self, tool):
        det = dict.fromkeys(("opencode", "claude", "codex", "gemini", "copilot_intellij", "copilot_vscode"), False)
        det[tool] = True
        with mock.patch.object(setup, "IS_WIN", False):
            return {str(dest): src for dest, src, _ in setup.build_links(det)}

    def test_codex_reads_the_shared_rules_directly(self):
        self.assertEqual(self.links("codex")[str(setup.CODEX_DIR / "AGENTS.md")], REPO / "AGENTS.md")

    def test_the_imports_of_claude_and_gemini_point_at_a_linked_file(self):
        for tool, folder, wrapper, line in (
                ("claude", setup.CLAUDE_DIR, "CLAUDE.md", "@~/.claude/AGENTS.md"),
                ("gemini", setup.GEMINI_DIR, "GEMINI.md", "@./AGENTS.md")):
            with self.subTest(tool=tool):
                self.assertEqual(self.links(tool)[str(folder / "AGENTS.md")], REPO / "AGENTS.md")
                self.assertIn(line, (REPO / "instructions" / wrapper).read_text(encoding="utf-8").splitlines())


if __name__ == "__main__":
    unittest.main()
