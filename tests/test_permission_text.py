import fnmatch
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEXT_FOLDERS = ("agents", "commands", "instructions", "skills")


def read(path):
    return path.read_text(encoding="utf-8-sig", errors="replace")


class GlobalPermissions(unittest.TestCase):
    """DEC-031: the default agent runs first-run, so the global opencode.json allows what first-run needs."""

    def permission(self):
        return json.loads(read(REPO / "opencode.json"))["permission"]

    def test_helper_scripts_are_allowed_after_the_catch_all(self):
        bash = self.permission()["bash"]
        order = list(bash)
        for name in ("git-context.py", "graph.py"):
            for exe in ("python", "python3"):
                rule = f"{exe} *scripts*{name}*"
                with self.subTest(rule=rule):
                    self.assertEqual(bash.get(rule), "allow")
                    self.assertGreater(order.index(rule), order.index("*"))

    def test_generated_files_may_be_edited_and_the_project_config_still_asks(self):
        edit = self.permission()["edit"]
        self.assertIsInstance(edit, dict)
        self.assertEqual(list(edit)[0], "*")
        self.assertEqual(edit["*"], "allow")  # DEC-038: any project file may be edited
        for rule in ("*.ai-framework/*", "*.ai-framework\\*", "*CONTEXT.md", "*_opencode.json"):
            with self.subTest(rule=rule):
                self.assertEqual(edit.get(rule), "allow")
        last = None
        for rule, action in edit.items():
            if fnmatch.fnmatchcase(".ai-framework.json", rule):
                last = action
        self.assertEqual(last, "ask")

    def test_the_framework_folder_may_be_read(self):
        external = self.permission()["external_directory"]
        self.assertEqual(list(external)[0], "*")
        self.assertEqual(external["*"], "ask")
        self.assertEqual(external.get("*ai-framework*"), "allow")


class CommitStaging(unittest.TestCase):
    """DEC-031: Check 4 stages the files of the PR by path, and file work goes through the built-in tools."""

    def live_texts(self):
        paths = [REPO / "AGENTS.md", REPO / "workflow-guide.md"]
        for folder in TEXT_FOLDERS:
            paths += sorted((REPO / folder).rglob("*.md"))
        return {path.relative_to(REPO).as_posix(): read(path) for path in paths}

    def test_no_live_instruction_stages_everything(self):
        for name, text in self.live_texts().items():
            with self.subTest(file=name):
                self.assertNotIn("git add .", text)
                self.assertNotIn("git add -A", text)

    def test_the_orchestrator_may_add_by_path(self):
        front = read(REPO / "agents" / "orchestrator.md").split("---")[1]
        self.assertIn('"git add *": allow', front)
        self.assertNotIn('"git add .": allow', front)

    def test_check_4_stages_the_files_of_the_pr(self):
        self.assertIn("git add <the files this PR created or changed>", read(REPO / "AGENTS.md"))

    def test_rule_1_sends_file_work_to_the_built_in_tools(self):
        text = read(REPO / "AGENTS.md")
        self.assertIn("Use the built-in tools for files, not the shell.", text)
        for cmdlet in ("Get-Content", "Get-ChildItem", "Test-Path", "New-Item", "Select-String"):
            with self.subTest(cmdlet=cmdlet):
                self.assertIn(cmdlet, text)


if __name__ == "__main__":
    unittest.main()
