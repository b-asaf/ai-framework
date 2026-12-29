#!/usr/bin/env python3
"""preToolUse hook for Copilot: applies the permission rules of opencode.json (DEC-060).

The rules stay in one file. As in OpenCode, the last matching rule wins. "allow" returns no decision,
so the editor's own approvals still apply. A hook that fails blocks the call.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RANK = {"allow": 0, "ask": 1, "deny": 2}
SHELL_TOOLS = {"bash", "powershell", "write_bash", "write_powershell"}
EDIT_TOOLS = {"edit", "create", "str_replace_editor", "apply_patch", "write"}
READ_TOOLS = {"view", "read", "grep", "rg"}
PATCHED = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.MULTILINE)
PROTECTED = re.compile(r"\.copilot/(hooks|settings)|scripts/copilot_guard\.py", re.IGNORECASE)


def decide(rules: dict, value: str) -> str:
    decision = "allow"
    for pattern, action in rules.items():
        expression = re.escape(pattern).replace(r"\*", ".*").replace(r"\?", ".")
        if re.fullmatch(expression, value, re.IGNORECASE | re.DOTALL):
            decision = action
    return decision


def commands(line: str) -> list:
    """Each command of a compound line, with a path to the program reduced to its name."""
    parts = re.split(r"&&|\|\||[;|&\n()`{}]|\$\(", line)
    program = re.compile(r'^\s*(?:"[^"]*[\\/]|\S*[\\/])?([\w-]+)(?:\.exe)?"?(?=\s|$)', re.IGNORECASE)
    return [program.sub(r"\1", part).strip() for part in parts if part.strip()]


def shell_values(fields: dict, args) -> list:
    return commands(str(fields.get("command") or fields.get("input") or ""))


def patch_values(fields: dict, args) -> list:
    return PATCHED.findall(str(fields.get("input") or fields.get("patch") or args))


def path_values(fields: dict, args) -> list:
    return [str(fields.get("path") or fields.get("filePath") or "")]


def pattern_values(fields: dict, args) -> list:
    return [str(fields.get("pattern") or "")]


TOOLS = {
    **{name: ("bash", shell_values) for name in SHELL_TOOLS},
    **{name: ("edit", path_values) for name in EDIT_TOOLS},
    **{name: ("read", path_values) for name in READ_TOOLS},
    "apply_patch": ("edit", patch_values),
    "glob": ("glob", pattern_values),
}


def targets(tool: str, args) -> tuple:
    """The rule set for a call and the values to match. No values means the call is not covered."""
    if tool not in TOOLS:
        return None, []
    kind, values = TOOLS[tool]
    return kind, values(args if isinstance(args, dict) else {}, args)


def judge(event: dict, permission: dict) -> tuple:
    args = event.get("toolArgs")
    if isinstance(args, str) and args.lstrip().startswith("{"):
        args = json.loads(args)
    kind, values = targets(str(event.get("toolName", "")).lower(), args)
    worst, matched = "allow", ""
    for value in values:
        value = value if kind == "bash" else value.replace("\\", "/")
        blocked = kind == "edit" and PROTECTED.search(value)
        action = "deny" if blocked else decide(permission.get(kind, {}), value)
        if RANK[action] > RANK[worst]:
            worst, matched = action, value
    return worst, matched


def answer(raw: str) -> dict:
    try:
        permission = json.loads((REPO / "opencode.json").read_text(encoding="utf-8"))["permission"]
        action, matched = judge(json.loads(raw), permission)
    except (OSError, ValueError, KeyError, AttributeError) as error:
        action, matched = "deny", f"the guard could not check this call: {error}"
    if action == "allow":
        return {}
    return {"permissionDecision": action, "permissionDecisionReason": f"ai-framework rule ({action}): {matched[:200]}"}


if __name__ == "__main__":
    print(json.dumps(answer(sys.stdin.read())))
