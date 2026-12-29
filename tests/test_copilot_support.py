"""DEC-060: the Copilot guard follows opencode.json, and the installer only touches its own files."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def run(script: str, stdin: str = "", *args: str) -> str:
    command = [sys.executable, str(REPO / "scripts" / script), *args]
    return subprocess.run(command, input=stdin, capture_output=True, text=True, check=False).stdout


def decision(tool: str, **args: str) -> str:
    event = {"toolName": tool, "toolArgs": json.dumps(args), "cwd": "."}
    return json.loads(run("copilot_guard.py", json.dumps(event))).get("permissionDecision", "none")


class GuardTest(unittest.TestCase):
    def test_shell_commands(self) -> None:
        cases = {"git status": "none", "git push origin main": "deny", "cd x && git commit -m y": "deny",
                 "Get-Content .env": "deny", '& "C:\\Git\\bin\\git.exe" push': "deny", "npm install": "ask"}
        for command, expected in cases.items():
            with self.subTest(command=command):
                self.assertEqual(decision("powershell", command=command), expected)

    def test_files(self) -> None:
        self.assertEqual(decision("view", path="D:\\app\\.env"), "deny")
        self.assertEqual(decision("view", path="D:\\app\\.env.example"), "none")
        self.assertEqual(decision("create", path="/app/.git/config"), "deny")
        self.assertEqual(decision("edit", path="/app/package.json"), "ask")
        self.assertEqual(decision("edit", path="/home/a/.copilot/hooks/ai-framework.json"), "deny")
        self.assertEqual(decision("apply_patch", input="*** Update File: src/a.ts\n*** Add File: .env\n"), "deny")

    def test_unreadable_input_is_denied(self) -> None:
        self.assertEqual(json.loads(run("copilot_guard.py", "not json"))["permissionDecision"], "deny")


class SetupTest(unittest.TestCase):
    def test_install_then_remove_leaves_other_files(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            own = home / "skills" / "mine" / "SKILL.md"
            own.parent.mkdir(parents=True)
            own.write_text("mine", encoding="utf-8")
            run("copilot_setup.py", "", "--home", folder)
            self.assertTrue((home / "copilot-instructions.md").exists())
            self.assertTrue((home / "skills" / "zoom-out" / "SKILL.md").exists())
            self.assertIn("preToolUse", (home / "hooks" / "ai-framework.json").read_text(encoding="utf-8"))
            run("copilot_setup.py", "", "--home", folder, "--remove")
            self.assertEqual([p.name for p in (home / "skills").iterdir()], ["mine"])
            self.assertFalse((home / "copilot-instructions.md").exists())
            self.assertTrue((REPO / "skills" / "zoom-out" / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
