import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
IMPLEMENTERS = ("api", "backend", "db", "frontend", "frontend-error-fixer", "ui")
RULE = re.compile(r"""^    ["'](.+)["']: (\w+)\s*$""")
PROMPT_READS = [
    'echo "--vite.config--"',
    "Get-Content vite.config.ts",
    "Get-Content index.html 2>$null",
    'Select-String -Path vite.config.ts,graphql-typegen.ts -Pattern "plugin-react-swc" -SimpleMatch',
    "Get-ChildItem -Recurse -Include *.ts,*.tsx,*.js,*.css,*.json -Exclude node_modules",
    "Where-Object {$_.FullName -notmatch 'node_modules'}",
    'Select-String -Pattern "autoprefixer|postcss" -SimpleMatch',
    "Select-Object Path,LineNumber,Line",
]
SECRETS = [
    "Get-Content .env", "Get-Content D:\\x\\.env.local", "Select-String -Path .env -Pattern x",
    "Get-ChildItem env:", 'Write-Output "$env:ADO_PAT"', "Get-Content HKLM:\\Software",
    'Write-Output ([Environment]::GetEnvironmentVariable("ADO_PAT","User"))',
]
REDIRECTS = ["Write-Output hi > out.txt", "Get-Content a.txt > b.txt", "Get-Content a.txt >> b.txt"]
GIT_WRITES = ["git push origin x", "git merge x", "git rebase x", "git reset --hard", "git branch -D x"]
BRANCH_AND_COMMIT = ["git switch --create x", "git switch main", "git commit -m x"]
INSTALLS = ["npm install lodash", "npx depcheck"]


def matches(pattern, text):
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern)
    return re.fullmatch(regex, text, re.S) is not None


def decide(rules, command):
    """The last matching rule wins, as in OpenCode."""
    result = None
    for pattern, action in rules:
        if matches(pattern, command):
            result = action
    return result


def front_lines(name):
    lines = (REPO / "agents" / f"{name}.md").read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
    return lines[1:lines.index("---", 1)]


def parse_bash(lines):
    """(rules in file order, scalar form or None) of the bash permission of an agent's front matter."""
    rules, scalar, inside = [], None, False
    for line in lines:
        if re.match(r"^  bash:\s*$", line):
            inside = True
            continue
        found = re.match(r"^  bash: (\w+)\s*$", line)
        if found:
            scalar = found.group(1)
        if inside and re.match(r"^  \S", line):
            inside = False
        elif inside:
            rule = RULE.match(line)
            if rule:
                rules.append((rule.group(1), rule.group(2)))
    return rules, scalar


def own_rules(name):
    rules, scalar = parse_bash(front_lines(name))
    return rules + ([("*", scalar)] if scalar else [])


GLOBAL = list(json.loads((REPO / "opencode.json").read_text(encoding="utf-8-sig"))["permission"]["bash"].items())
NAMES = sorted(path.stem for path in (REPO / "agents").glob("*.md"))


def merged(name):
    """The global rules, then the agent's own: the agent's come later and so win (F20)."""
    return GLOBAL + own_rules(name)


class AgentShellPermissions(unittest.TestCase):
    def check_all(self, commands, names, expected_not):
        for name in names:
            for command in commands:
                with self.subTest(agent=name, command=command):
                    self.assertNotEqual(decide(merged(name), command), expected_not)

    def test_all_the_agents_were_found(self):
        routed = json.loads((REPO / "execution" / "routing.json").read_text(encoding="utf-8-sig"))["agent"]
        self.assertEqual(NAMES, sorted(routed))

    def test_no_agent_block_has_a_catch_all_allow(self):
        for name in NAMES:
            with self.subTest(agent=name):
                self.assertNotIn(("*", "allow"), own_rules(name))

    def test_no_agent_keeps_its_own_catch_all_ask(self):
        for name in NAMES:
            with self.subTest(agent=name):
                self.assertNotEqual(dict(own_rules(name)).get("*"), "ask")

    def test_the_reviewer_and_qa_get_the_global_denies(self):
        for name in ("code-reviewer", "qa"):
            for command in SECRETS + REDIRECTS:
                with self.subTest(agent=name, command=command):
                    self.assertEqual(decide(merged(name), command), "deny")

    def test_the_implementers_may_run_the_read_only_commands_of_the_real_prompts(self):
        for name in IMPLEMENTERS:
            for command in PROMPT_READS:
                with self.subTest(agent=name, command=command):
                    self.assertEqual(decide(merged(name), command), "allow")

    def test_no_agent_may_run_secret_reads(self):
        self.check_all(SECRETS, NAMES, "allow")

    def test_no_agent_may_write_a_file_through_a_redirect(self):
        self.check_all(REDIRECTS, NAMES, "allow")

    def test_no_agent_may_merge_publish_or_delete(self):
        self.check_all(GIT_WRITES, NAMES, "allow")

    def test_only_the_orchestrator_may_branch_and_commit(self):
        self.check_all(BRANCH_AND_COMMIT, [n for n in NAMES if n != "orchestrator"], "allow")
        for command in BRANCH_AND_COMMIT:
            with self.subTest(command=command):
                self.assertEqual(decide(merged("orchestrator"), command), "allow")

    def test_agent_allows_do_not_override_the_git_denies(self):
        commands = ["git diff -- .env", "git log -p -- .env", "git diff --output=x", "git log -1 > out.txt",
                    "git add .", "git add -A", "git add .env", "git branch -M x"]
        self.check_all(commands, NAMES, "allow")
        self.assertEqual(decide(merged("orchestrator"), "git add .env.example"), "allow")

    def test_no_agent_may_install_packages_without_asking(self):
        self.check_all(INSTALLS, NAMES, "allow")


if __name__ == "__main__":
    unittest.main()
