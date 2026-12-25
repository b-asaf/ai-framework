import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
IMPLEMENTERS = ("api", "backend", "db", "frontend", "frontend-error-fixer", "ui")


def no_duplicates(pairs):
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key in a JSON object")
    return dict(pairs)


CONFIG = json.loads((REPO / "opencode.json").read_text(encoding="utf-8-sig"), object_pairs_hook=no_duplicates)
EDIT = list(CONFIG["permission"]["edit"].items())
READ = list(CONFIG["permission"]["read"].items())

DENIED = [
    r"D:\p\.git\config", "/p/.git/hooks/pre-push", r"D:\p\.env", r"D:\p\.env.local", r"D:\p\.npmrc",
    r"D:\p\certs\server.pem", r"D:\p\app.key", r"D:\p\release.jks", r"D:\p\store.p12",
    r"C:\Users\x\.ssh\id_rsa", r"D:\p\.git-credentials",
]
ASKED = [
    r"D:\p\package.json", r"D:\p\package-lock.json", r"D:\p\yarn.lock", r"D:\p\pnpm-lock.yaml", r"D:\p\pom.xml",
    r"D:\p\build.gradle", r"D:\p\requirements-dev.txt", r"D:\p\pyproject.toml", r"D:\p\.ai-framework.json",
    r"D:\p\.github\workflows\ci.yml", "/p/.github/workflows/ci.yml", r"D:\p\.husky\pre-commit",
    r"D:\p\azure-pipelines.yml", r"D:\ai-framework\agents\qa.md", r"D:\ai-framework\AGENTS.md",
    r"D:\ai-framework\opencode.json", "/home/x/ai-framework/agents/qa.md",
]
ALLOWED = [
    r"D:\p\src\app.ts", r"D:\p\src\vite-env.d.ts", r"D:\p\.env.example", r"D:\p\.gitignore",
    r"D:\p\.ai-framework\project-overview\stack.md", r"D:\p\CONTEXT.md", r"D:\p\_opencode.json",
    r"D:\ai-framework-new\agents\qa.md", r"D:\p\docs\notes.key.md", r"D:\p\src\keys.ts",
]


def matches(pattern, text):
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern)
    return re.fullmatch(regex, text, re.S) is not None


def decide(path):
    """The last matching rule wins, as in OpenCode."""
    result = None
    for pattern, action in EDIT:
        if matches(pattern, path):
            result = action
    return result


def agent_front(name):
    lines = (REPO / "agents" / f"{name}.md").read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
    return lines[1:lines.index("---", 1)]


class SecretReads(unittest.TestCase):
    def decision(self, path):
        return [action for pattern, action in READ if matches(pattern, path)][-1]

    def test_secret_files_cannot_be_read(self):
        for path in (p for p in DENIED if ".git\\" not in p and "/.git/" not in p):
            with self.subTest(path=path):
                self.assertEqual(self.decision(path), "deny")

    def test_other_files_can_be_read(self):
        for path in ALLOWED:
            with self.subTest(path=path):
                self.assertEqual(self.decision(path), "allow")


class EditPermissions(unittest.TestCase):
    """DEC-038: agents may edit any project file; sensitive files ask, `.git/` and secret files are denied."""

    def check(self, paths, expected):
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(decide(path), expected)

    def test_the_catch_all_comes_first_and_allows(self):
        self.assertEqual(EDIT[0], ("*", "allow"))

    def test_git_internals_and_secret_files_are_denied(self):
        self.check(DENIED, "deny")

    def test_manifests_ci_and_the_live_framework_ask(self):
        self.check(ASKED, "ask")

    def test_other_project_files_and_the_exceptions_are_allowed(self):
        self.check(ALLOWED, "allow")

    def test_the_implementers_have_no_edit_or_write_map_of_their_own(self):
        """Their own map would come after the global rules and override the denies."""
        for name in IMPLEMENTERS:
            keys = [line for line in agent_front(name) if re.match(r"^  (edit|write):", line)]
            with self.subTest(agent=name):
                self.assertEqual(keys, [])


if __name__ == "__main__":
    unittest.main()
