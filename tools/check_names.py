#!/usr/bin/env python3
"""Fail when a tracked file or file name contains a real name listed in a private map.

    python tools/check_names.py                 map: AI_FRAMEWORK_NAMES_MAP, else ../ai-framework-private/names-map.txt
    python tools/check_names.py --map FILE      a map with one "real=>generic" line per name
    python tools/check_names.py --repo DIR      another repository (default: the current folder)

The map stays outside the repository. Without it the check is skipped (exit 0), so a clone or
a CI run that has no map never needs the names. The output is path:line only: a name is never
printed, and the part of a path that matches is shown as ***.
Exit codes: 0 clean or skipped, 1 a name was found, 2 the map or git could not be read.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ENV = "AI_FRAMEWORK_NAMES_MAP"
MIN_LENGTH = 3


class GuardError(Exception):
    """git or the map could not be read."""


def _parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--map", default=None, help="the private names map")
    parser.add_argument("--repo", default=".", help="the repository to check")
    return parser.parse_args(argv)


def _map_path(arg, repo):
    if arg:
        return Path(arg)
    if os.environ.get(ENV):
        return Path(os.environ[ENV])
    return repo.parent / "ai-framework-private" / "names-map.txt"


def _load_terms(path):
    """The lowercase left sides of the map. A doubled backslash also matches a single one."""
    terms = set()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        old = line.partition("=>")[0].strip().lower() if "=>" in line else ""
        if len(old) >= MIN_LENGTH:
            terms.update((old, old.replace("\\\\", "\\")))
    return sorted(terms)


def _tracked(repo):
    done = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True)
    if done.returncode:
        raise GuardError(f"error: git ls-files failed in {repo}")
    return [name.decode("utf-8", "replace") for name in done.stdout.split(b"\0") if name]


def _line_hits(rel, data, terms):
    if b"\0" in data[:8000]:
        return []
    text = data.decode("utf-8", "replace").lower()
    return [f"{rel}:{n}" for n, line in enumerate(text.splitlines(), 1) if any(t in line for t in terms)]


def _hits(repo, terms):
    found = []
    for rel in _tracked(repo):
        if any(t in rel.lower() for t in terms):
            found.append(f"{rel} (file name)")
        try:
            data = (repo / rel).read_bytes()
        except OSError:
            continue
        found += _line_hits(rel, data, terms)
    return found


def _mask(text, terms):
    pattern = re.compile("|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)), re.I)
    return pattern.sub("***", text)


def main(argv=None):
    args = _parse_args(argv)
    repo = Path(args.repo).resolve()
    path = _map_path(args.map, repo)
    if not path.is_file():
        print("names map not found, check skipped")
        return 0
    try:
        terms = _load_terms(path)
        hits = _hits(repo, terms) if terms else []
    except (OSError, UnicodeDecodeError, GuardError) as error:
        print(str(error), file=sys.stderr)
        return 2
    if not terms:
        print("names map has no usable name, check skipped")
        return 0
    if hits:
        print("\n".join(_mask(hit, terms) for hit in hits))
        print(f"{len(hits)} hit(s): a name from the private map is in a tracked file or file name")
        return 1
    print("clean: no name of the private map in a tracked file")
    return 0


if __name__ == "__main__":
    sys.exit(main())
