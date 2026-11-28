import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# The commands of the 13 permission prompts of the first bta-frontend session, one per pipeline element.
ALLOWED = [
    'Get-Content .ai-framework.json -ErrorAction SilentlyContinue',
    'Get-ChildItem -Force -Name', 'Select-Object -First 50',
    'Test-Path .ai-framework', 'Test-Path .ai-framework\\project-overview',
    'Get-ChildItem -Path . -Force -Name', 'Select-Object -First 100',
    'Get-ChildItem -Path .husky -Force',
    'Select-String -Pattern "nx.json|turbo.json|pnpm-workspace|lerna"',
    'Get-ChildItem -Path D:\\BTA\\bta-frontend\\src\\redux\\slices -Directory',
    'Select-Object -ExpandProperty Name',
    'Get-ChildItem -Path D:\\BTA\\bta-frontend\\src\\hooks -Filter "*.ts" -File',
    'Get-ChildItem "C:\\Users\\ASAFB1\\.config\\opencode\\skills\\project-overview" -Recurse -Name',
    'Get-ChildItem src\\i18n\\translations -Name 2>$null', 'Write-Output "---pipelines---"',
    'Get-Content azure-pipelines.yml -TotalCount 40 -ErrorAction SilentlyContinue',
    'Get-ChildItem .husky -Name',
    'New-Item -ItemType Directory -Force -Path ".ai-framework\\project-overview\\sub"', 'Out-Null',
    'Test-Path .opencode.json', 'Test-Path opencode.json', 'Select-String "opencode"',
    'Test-Path .ai-framework\\workflow-guide.md', 'Get-ChildItem .ai-framework -Recurse',
]
DENIED = ['Get-Content .env', 'Get-Content D:\\BTA\\bta-backend\\.env.local', 'Select-String -Path .env -Pattern x']
ASKED = ['Remove-Item -Recurse foo', 'New-Item -ItemType File x.txt', 'Set-Content a.txt hi', 'curl http://example.com']


def matches(pattern, text):
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern)
    return re.fullmatch(regex, text, re.S) is not None


def decide(rules, subject):
    """The last matching rule wins, as in OpenCode."""
    result = None
    for pattern, action in rules.items():
        if matches(pattern, subject):
            result = action
    return result


class ShellPermissions(unittest.TestCase):
    """DEC-031 (amended): the default agent may run the read-only cmdlets a first-run scan uses."""

    def setUp(self):
        self.permission = json.loads((REPO / "opencode.json").read_text(encoding="utf-8"))["permission"]
        self.bash = self.permission["bash"]

    def test_the_commands_of_the_real_prompts_are_allowed(self):
        for command in ALLOWED:
            with self.subTest(command=command):
                self.assertEqual(decide(self.bash, command), "allow")

    def test_env_files_cannot_be_read_through_the_shell(self):
        for command in DENIED:
            with self.subTest(command=command):
                self.assertEqual(decide(self.bash, command), "deny")

    def test_commands_that_change_files_still_ask(self):
        for command in ASKED:
            with self.subTest(command=command):
                self.assertEqual(decide(self.bash, command), "ask")

    def test_the_catch_all_is_still_first(self):
        self.assertEqual(list(self.bash)[0], "*")

    def test_the_framework_link_folder_may_be_read(self):
        external = self.permission["external_directory"]
        for path in ("C:\\Users\\ASAFB1\\.config\\opencode\\skills\\x\\SKILL.md", "D:\\ai-framework\\skills\\x"):
            with self.subTest(path=path):
                self.assertEqual(decide(external, path), "allow")
        self.assertEqual(decide(external, "C:\\Users\\ASAFB1\\.ssh\\id_rsa"), "ask")


class FirstRunGraphStep(unittest.TestCase):
    def test_the_graph_build_is_not_optional(self):
        text = (REPO / "skills" / "first-run-analysis" / "SKILL.md").read_text(encoding="utf-8-sig")
        self.assertIn("never skip it because you judge it unnecessary or risky", text)
        self.assertIn("AGENTS.md rule 12 allows it", text)
        self.assertIn("Skip it only when the script itself prints `STATUS: ERROR`", text)


if __name__ == "__main__":
    unittest.main()
