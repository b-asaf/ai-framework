import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
USER_ONLY = ("excalidraw-sequence-diagram", "improve-codebase-architecture")
KEY = "disable-model-invocation"


def read(relative):
    return (REPO / relative).read_text(encoding="utf-8-sig")


def frontmatter(relative):
    block = read(relative).split("---")[1]
    return dict(line.split(": ", 1) for line in block.strip().splitlines() if ": " in line)


def skill_files():
    return sorted((REPO / "skills").glob("*/SKILL.md"))


class SkillInvocation(unittest.TestCase):
    """Claude Code honors disable-model-invocation, so only skills that the developer alone asks for may carry it."""

    def test_only_the_user_only_skills_carry_the_key(self):
        for path in skill_files():
            name = path.parent.name
            with self.subTest(skill=name):
                has_key = KEY in frontmatter(path.relative_to(REPO).as_posix())
                self.assertEqual(has_key, name in USER_ONLY)

    def test_user_only_skills_say_so(self):
        for name in USER_ONLY:
            with self.subTest(skill=name):
                self.assertTrue(frontmatter(f"skills/{name}/SKILL.md")["description"].startswith("User-invoked"))

    def test_the_budget_skills_say_they_load_automatically(self):
        for name in ("caveman", "handoff"):
            with self.subTest(skill=name):
                description = frontmatter(f"skills/{name}/SKILL.md")["description"]
                self.assertNotIn("User-invoked", description)
                self.assertIn("automatically", description)
        rule = read("AGENTS.md")
        self.assertIn("`caveman` and `handoff`", rule)

    def test_first_run_has_one_entry_point_for_the_developer(self):
        description = frontmatter("skills/first-run-analysis/SKILL.md")["description"]
        self.assertIn("`/first-run`", description)
        row = [line for line in read("README.md").splitlines() if line.startswith("| `first-run-analysis`") and "Re-scan" in line]
        self.assertEqual(len(row), 1)
        self.assertIn("/first-run", row[0])


class HuskyText(unittest.TestCase):
    """DEC-032: a repository with core.hooksPath has no framework gate; the text says it once."""

    def test_the_git_hooks_skill_does_not_nag_at_every_handoff(self):
        text = read("skills/git-hooks/SKILL.md")
        self.assertNotIn("warn on every task handoff", text)
        self.assertIn("DEC-032", text)
        self.assertIn("writes and edits no hook-manager files", text)

    def test_the_decision_records_the_gap(self):
        text = read("docs/decisions/DEC-032-husky-repos-have-no-framework-push-gate.md")
        self.assertIn("**Status:** Accepted", text)
        self.assertTrue(re.search(r"known gap", text))


if __name__ == "__main__":
    unittest.main()
