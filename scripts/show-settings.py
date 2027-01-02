#!/usr/bin/env python3
"""Print the shared settings that apply to a repository and the file each one comes from (DEC-066)."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from execution.verification import settings  # noqa: E402

DEFAULTS = {"maxDiffLines": 400, "reviewCycles": 2, "coverage.minChangedLines": 90, "quickLane.maxFiles": 3,
            "quickLane.maxLines": 60, "xray.url": "", "xray.watches": [], "workItem.autoState": True}


def lines(repo: Path) -> list:
    config, sources = settings.load(repo)
    shown = []
    for key, default in DEFAULTS.items():
        parent, _, child = key.rpartition(".")
        block = config.get(parent, {}) if parent else config
        value = block.get(child, default) if isinstance(block, dict) else default
        shown.append(f"{key}: {json.dumps(value)}  ({sources.get(key, 'default')})")
    return shown


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    try:
        print(*lines(parser.parse_args(argv).repo), sep="\n")
    except settings.SettingsError as error:
        print(f"STATUS: ERROR\n{error}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
