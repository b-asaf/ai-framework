import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def read(relative):
    return (REPO / relative).read_text(encoding="utf-8")


class ProjectSkillsAndDocs(unittest.TestCase):
    def test_the_conflict_rule_is_stated(self):
        rules = read("AGENTS.md")
        for phrase in ("## Project skills and docs", "the project wins on code style", "never grants a permission"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, rules)

    def test_first_run_records_them_and_writes_the_stack_file_last(self):
        skill = read("skills/first-run-analysis/SKILL.md")
        self.assertIn("## Project skills and docs", skill)
        self.assertIn("**Write `stack.md` last**", skill)


if __name__ == "__main__":
    unittest.main()
