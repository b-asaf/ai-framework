#!/usr/bin/env python3
"""Wire this framework into the Copilot harness (VS Code Agents window). --remove undoes it (DEC-060)."""
import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import setup  # noqa: E402  (the installer's link helpers)


def links(home: Path) -> list:
    found = [(home / "skills" / s.name, s, "dir") for s in sorted((REPO / "skills").iterdir()) if s.is_dir()]
    return found + [(home / "copilot-instructions.md", REPO / "AGENTS.md", "file")]


def hook_config() -> str:
    command = f'"{Path(sys.executable).as_posix()}" "{(REPO / "scripts" / "copilot_guard.py").as_posix()}"'
    hook = {"type": "command", "bash": command, "powershell": f"& {command}", "timeoutSec": 30}
    return json.dumps({"version": 1, "hooks": {"preToolUse": [hook]}}, indent=2) + "\n"


def is_ours(link: Path, target: Path) -> bool:
    """A link to the target, or an unchanged copy of the file on a system without symlinks."""
    if not link.exists():
        return link.is_symlink() and REPO in link.resolve().parents
    if link.resolve() == target.resolve():
        return True
    return link.is_file() and link.read_bytes() == target.read_bytes()


def install(home: Path) -> int:
    hook = home / "hooks" / "ai-framework.json"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(hook_config(), encoding="utf-8")
    skipped = 0
    for link, target, kind in links(home):
        if is_ours(link, target):
            continue
        if link.exists() or link.is_symlink():
            setup.warn(f"left as it is, not from this framework: {link}")
            skipped += 1
            continue
        link.parent.mkdir(parents=True, exist_ok=True)
        setup.make_link(link, target, kind)
    setup.ok(f"guard hook and {len(links(home)) - skipped} links in {home}")
    return 1 if skipped else 0


def remove(home: Path) -> int:
    (home / "hooks" / "ai-framework.json").unlink(missing_ok=True)
    for link, target, _ in links(home):
        if is_ours(link, target):
            setup.remove_existing(link)
    setup.ok(f"removed the framework from {home}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remove", action="store_true")
    parser.add_argument("--home", type=Path, default=Path.home() / ".copilot")
    options = parser.parse_args()
    sys.exit((remove if options.remove else install)(options.home))
