"""Guards for DEC-028 (S.4, S.5, S.12f): the six implementers stay in step, no skill is orphaned, the stack file has one name."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
IMPLEMENTERS = ("api", "backend", "db", "frontend", "frontend-error-fixer", "ui")
TEXT_FOLDERS = ("agents", "commands", "instructions", "skills")
OLD_STACK = "sub/stack.md"
BACKEND_EXTRA = ['"git status *": allow', '"python -m unittest": allow', '"python -m unittest *": allow', '"python -m lizard *": allow']


def read(path):
    return path.read_text(encoding="utf-8-sig", errors="replace")


def bash_rules(agent):
    """The rule lines of the `bash:` block in an agent's front matter, in file order."""
    front = read(REPO / "agents" / f"{agent}.md").split("---")[1]
    rules, inside = [], False
    for line in front.splitlines():
        if re.match(r"^  bash:\s*$", line):
            inside = True
            continue
        if inside and re.match(r"^  \S", line):
            inside = False
        if inside and line.strip():
            rules.append(line.strip())
    return rules


def skill_folders():
    return sorted(path for path in (REPO / "skills").iterdir() if path.is_dir())


def instruction_texts():
    texts = {"AGENTS.md": read(REPO / "AGENTS.md"), "README.md": read(REPO / "README.md")}
    for folder in TEXT_FOLDERS:
        for path in sorted((REPO / folder).rglob("*.md")):
            texts[path.relative_to(REPO).as_posix()] = read(path)
    return texts


class ImplementerDrift(unittest.TestCase):
    def test_the_six_share_the_same_bash_rules(self):
        """DEC-028 drift guard, after DEC-038 removed their own edit and write maps: the bash block is what is left to repeat.
        `backend` runs the Python tests and lizard of this framework's own style of project, so it adds four lines."""
        shared = bash_rules("api")
        self.assertTrue(shared)
        for agent in IMPLEMENTERS:
            with self.subTest(agent=agent):
                rules = bash_rules(agent)
                if agent == "backend":
                    self.assertTrue(set(BACKEND_EXTRA) <= set(rules))
                    rules = [rule for rule in rules if rule not in BACKEND_EXTRA]
                self.assertEqual(rules, shared)

    def test_every_implementer_loads_build_verify(self):
        for agent in IMPLEMENTERS:
            with self.subTest(agent=agent):
                self.assertIn("- `build-verify`", read(REPO / "agents" / f"{agent}.md"))

    def test_every_implementer_loads_agent_guidelines_and_code_graph(self):
        for agent in IMPLEMENTERS:
            text = read(REPO / "agents" / f"{agent}.md")
            with self.subTest(agent=agent):
                self.assertIn("- `agent-guidelines`", text)
                self.assertIn("- `code-graph`", text)

    def test_the_agents_that_use_the_code_graph_may_run_its_script(self):
        users = ("architect", "code-reviewer", "orchestrator", *IMPLEMENTERS)
        for agent in users:
            front = read(REPO / "agents" / f"{agent}.md").split("---")[1]
            with self.subTest(agent=agent):
                self.assertIn('"python *scripts*graph.py*": allow', front)
                self.assertIn('"python3 *scripts*graph.py*": allow', front)
        for agent in ("architect", "code-reviewer"):
            with self.subTest(agent=agent):
                self.assertIn("- `code-graph`", read(REPO / "agents" / f"{agent}.md"))


class SkillSet(unittest.TestCase):
    def test_every_skill_folder_has_a_skill_file_or_is_the_routing_data(self):
        """skill-routing holds skill-rules.json, which agents read (AGENTS.md rule 8); every other folder holds a SKILL.md."""
        for folder in skill_folders():
            with self.subTest(skill=folder.name):
                if folder.name == "skill-routing":
                    self.assertTrue((folder / "skill-rules.json").is_file())
                else:
                    self.assertTrue((folder / "SKILL.md").is_file())

    def test_every_skill_is_named_outside_its_own_folder(self):
        texts = instruction_texts()
        for folder in skill_folders():
            name = folder.name
            pattern = re.compile(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])")
            own = f"skills/{name}/"
            named = [path for path, text in texts.items() if not path.startswith(own) and pattern.search(text)]
            with self.subTest(skill=name):
                self.assertTrue(named, f"{name} is named by no agent, command, skill, instruction file, AGENTS.md or README")


class StackFileName(unittest.TestCase):
    def test_nothing_names_the_old_spelling(self):
        found = [path for path, text in instruction_texts().items() if OLD_STACK in text]
        self.assertEqual(found, [])

    def test_the_skill_template_has_the_flat_stack_file(self):
        self.assertTrue((REPO / "skills" / "project-overview" / "stack.md").is_file())
        self.assertFalse((REPO / "skills" / "project-overview" / "sub" / "stack.md").exists())


if __name__ == "__main__":
    unittest.main()
