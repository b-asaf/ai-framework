import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# The commands of the 13 permission prompts of the first project-a session, one per pipeline element.
ALLOWED = [
    'Get-Content .ai-framework.json -ErrorAction SilentlyContinue',
    'Get-ChildItem -Force -Name', 'Select-Object -First 50',
    'Test-Path .ai-framework', 'Test-Path .ai-framework\\project-overview',
    'Get-ChildItem -Path . -Force -Name', 'Select-Object -First 100',
    'Get-ChildItem -Path .husky -Force',
    'Select-String -Pattern "nx.json|turbo.json|pnpm-workspace|lerna"',
    'Get-ChildItem -Path D:\\projects\\project-a\\src\\redux\\slices -Directory',
    'Select-Object -ExpandProperty Name',
    'Get-ChildItem -Path D:\\projects\\project-a\\src\\hooks -Filter "*.ts" -File',
    'Get-ChildItem "C:\\Users\\user\\.config\\opencode\\skills\\project-overview" -Recurse -Name',
    'Get-ChildItem src\\i18n\\translations -Name 2>$null', 'Write-Output "---pipelines---"',
    'Get-Content azure-pipelines.yml -TotalCount 40 -ErrorAction SilentlyContinue',
    'Get-ChildItem .husky -Name',
    'New-Item -ItemType Directory -Force -Path ".ai-framework\\project-overview\\sub"', 'Out-Null',
    'Test-Path .opencode.json', 'Test-Path opencode.json', 'Select-String "opencode"',
    'Test-Path .ai-framework\\workflow-guide.md', 'Get-ChildItem .ai-framework -Recurse',
]
DENIED = ['Get-Content .env', 'Get-Content D:\\projects\\project-b\\.env.local', 'Select-String -Path .env -Pattern x']
ASKED = ['Remove-Item -Recurse foo', 'npm install lodash', 'curl http://example.com']
ENV_READS = [
    'Get-Content env:ADO_PAT', 'Get-ChildItem env:', 'Get-ChildItem Env:\\', 'Test-Path env:GITHUB_TOKEN',
    'Write-Output "$env:ADO_PAT"', 'Write-Output $ENV:GITLAB_TOKEN', 'Select-String -Path env:X -Pattern a',
    'Get-ChildItem HKCU:\\Environment', 'Get-Content HKLM:\\Software',
    'Write-Output ([Environment]::GetEnvironmentVariable("ADO_PAT","User"))',
    'Write-Output (Get-Content .env)', 'Write-Output (Select-String -Path .env -Pattern x)',
]
SECRET_RULES = [
    "*Get-Content*.env*", "*Select-String*.env*", "*env:*", "*Env:*", "*ENV:*",
    "*HKCU:*", "*HKLM:*", "*GetEnvironmentVariable*", "*Environment]::*",
    "* > *", "*>>*",
]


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

    def test_environment_and_registry_reads_are_denied(self):
        for command in ENV_READS:
            with self.subTest(command=command):
                self.assertEqual(decide(self.bash, command), "deny")

    def test_the_secret_denies_are_the_last_rules_so_nothing_overrides_them(self):
        self.assertEqual(list(self.bash)[-len(SECRET_RULES):], SECRET_RULES)
        for rule in SECRET_RULES:
            with self.subTest(rule=rule):
                self.assertEqual(self.bash[rule], "deny")

    def test_risky_commands_still_ask(self):
        for command in ASKED:
            with self.subTest(command=command):
                self.assertEqual(decide(self.bash, command), "ask")

    def test_an_ask_never_weakens_a_deny(self):
        for command in ('git push origin install-fix', 'git commit -m "deploy"', 'gh release publish'):
            with self.subTest(command=command):
                self.assertEqual(decide(self.bash, command), "deny")

    def test_the_catch_all_is_still_first(self):
        self.assertEqual(list(self.bash)[0], "*")

    def test_the_framework_link_folder_may_be_read(self):
        external = self.permission["external_directory"]
        for path in ("C:\\Users\\user\\.config\\opencode\\skills\\x\\SKILL.md", "D:\\ai-framework\\skills\\x"):
            with self.subTest(path=path):
                self.assertEqual(decide(external, path), "allow")
        self.assertEqual(decide(external, "C:\\Users\\user\\.ssh\\id_rsa"), "ask")


class FirstRunGraphStep(unittest.TestCase):
    def test_the_graph_build_is_not_optional(self):
        text = (REPO / "skills" / "first-run-analysis" / "SKILL.md").read_text(encoding="utf-8-sig")
        self.assertIn("never skip it because you judge it unnecessary or risky", text)
        self.assertIn("AGENTS.md rule 12 allows it", text)
        self.assertIn("Skip it only when the script itself prints `STATUS: ERROR`", text)


if __name__ == "__main__":
    unittest.main()
