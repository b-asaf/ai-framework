"""DEC-063: branch switching cannot reset a branch, and a scripts-only change needs no dependency approval."""
import json
import sys
import unittest
from pathlib import Path

from execution.verification.checks import dependency_change as dc

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tests"))


def paths(before: dict, after: dict) -> list:
    files = {"a:web/package.json": json.dumps(before), "b:web/package.json": json.dumps(after)}
    return dc.dependency_paths(["web/package.json"], "a", "b", run_git=lambda argv: files[argv[1]])


class ScriptsOnlyTest(unittest.TestCase):
    base = {"dependencies": {"x": "1"}, "scripts": {"lint": "a"}}

    def test_an_own_script_is_not_a_dependency_change(self) -> None:
        self.assertEqual(paths(self.base, dict(self.base, scripts={"lint": "b", "format": "c"})), [])

    def test_dependencies_and_install_scripts_still_need_approval(self) -> None:
        for after in (dict(self.base, dependencies={"x": "2"}),
                      dict(self.base, scripts={"lint": "a", "postinstall": "node x.js"}),
                      dict(self.base, overrides={"y": "1"})):
            with self.subTest(after=after):
                self.assertEqual(paths(self.base, after), ["web/package.json"])


class SwitchRulesTest(unittest.TestCase):
    def test_orchestrator_cannot_reset_a_branch(self) -> None:
        text = (REPO / "agents" / "orchestrator.md").read_text(encoding="utf-8")
        self.assertNotIn("git checkout -b", text)
        for rule in ('"git switch *": allow', '"git switch -*": deny', '"git switch --create *": allow'):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)

    def test_no_resetting_or_forcing_switch_is_allowed(self) -> None:
        from test_agent_shell_permissions import decide, merged
        for command in ("git checkout -B x", "git switch -C x", "git switch x -f", "git switch --force-create x",
                        "git switch --create x --force"):
            with self.subTest(command=command):
                self.assertEqual(decide(merged("orchestrator"), command), "deny")


if __name__ == "__main__":
    unittest.main()
