#!/usr/bin/env python3
"""Static analysis gate: lizard (complexity) and jscpd (duplication) on the given paths.

Only findings on lines this branch changed can fail it; older ones are printed as CONTEXT. --all judges whole
files. Nothing is written into the project (F26): the jscpd report goes to a temporary folder. A run that analyzed no files is reported as NOT_ANALYZED, never as a pass (F29).

Exit codes: 0 OK, PARTIAL or NOT_APPLICABLE; 1 a threshold failed; 2 usage error; 3 a tool is missing or broke.
"""
import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changed_lines as diff_scope  # noqa: E402

CCN_LIMIT = 10
DUP_LIMIT = 10.0
MIN_LINES = 5
MIN_TOKENS = 50
LARGE_FILE_LINES = 50
CODE_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".py", ".cs", ".go"}
SKIP_DIRS = {".git", "node_modules", ".jscpd-report"}
ANSI = re.compile(r"\x1b\[[0-9;]*m")
WARNING = re.compile(r".+:\d+: warning: .+")
NUMBER = re.compile(r"\d+(?:\.\d+)?")
SPAN = re.compile(r"(.+):(\d+): warning: .* (\d+) length")
NEW_CLONE_SHARE = 0.5


class Check(NamedTuple):
    verdict: str
    details: list
    reason: str = ""
    install: str = ""


def parse_lizard_warnings(text):
    return [line.strip() for line in text.splitlines() if WARNING.fullmatch(line.strip())]


def parse_jscpd_total(text):
    """Read the Total row of jscpd's console table; return None when it is not there."""
    for line in ANSI.sub("", text).splitlines():
        if "Total:" not in line:
            continue
        numbers = NUMBER.findall(line.split("Total:", 1)[1])
        if len(numbers) < 8:
            continue
        return {
            "files": int(numbers[0]),
            "lines": int(numbers[1]),
            "clones": int(numbers[3]),
            "percent": float(numbers[5]),
        }
    return None


def classify_duplication(total, largest_lines):
    if total is None:
        return "ERROR", "could not read the jscpd summary"
    if total["files"] == 0:
        if largest_lines >= LARGE_FILE_LINES:
            return "ERROR", "jscpd analyzed no files although an input file has %d lines" % largest_lines
        return "NOT_ANALYZED", "no input file reached the minimum block size (%d lines, %d tokens)" % (
            MIN_LINES,
            MIN_TOKENS,
        )
    if total["percent"] > DUP_LIMIT:
        return "FAIL", "duplication %.2f%% is above the %g%% limit" % (total["percent"], DUP_LIMIT)
    return "OK", ""


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, ANSI.sub("", proc.stdout + "\n" + proc.stderr)


def collect_files(paths):
    files, missing = [], []
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            if path.suffix.lower() in CODE_SUFFIXES:
                files.append(path)
        elif path.is_dir():
            files += [
                f
                for f in sorted(path.rglob("*"))
                if f.is_file() and f.suffix.lower() in CODE_SUFFIXES and not SKIP_DIRS.intersection(f.parts)
            ]
        else:
            missing.append(raw)
    return files, missing


def line_count(path):
    return len(path.read_text(encoding="utf-8", errors="replace").splitlines())


def touches(warning, scope):
    """True when the function of a lizard warning holds a changed line; an unreadable warning counts."""
    found = SPAN.match(warning)
    if scope is None or not found:
        return True
    path, start, length = Path(found[1]).resolve(), int(found[2]), int(found[3])
    return bool(scope.get(path, set()) & set(range(start, start + length)))


def judge_warnings(warnings, scope):
    new = [w for w in warnings if touches(w, scope)]
    details = ["WARNING: " + w for w in new] + ["CONTEXT: " + w for w in warnings if w not in new]
    return Check("FAIL" if new else "OK", details)


def check_complexity(names, scope=None):
    if importlib.util.find_spec("lizard") is None:
        return Check("ERROR", [], "lizard is not installed", "pip install lizard")
    try:
        code, text = run([sys.executable, "-m", "lizard", "--warnings_only", "--CCN", str(CCN_LIMIT), *names])
    except OSError as exc:
        return Check("ERROR", [], "could not run lizard: %s" % exc)
    warnings = parse_lizard_warnings(text)
    if warnings:
        return judge_warnings(warnings, scope)
    if code != 0:
        first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "no output")
        return Check("ERROR", [], "lizard exited %d without a warning: %s" % (code, first))
    return Check("OK", [])


def new_duplicate_lines(clones, scope):
    """Changed lines inside a clone side that is mostly changed: a pasted block, not an edit to an old clone."""
    found = set()
    for side in (clone[key] for clone in clones for key in ("firstFile", "secondFile")):
        path = Path(side["name"]).resolve()
        lines = set(range(side["start"], side["end"] + 1))
        changed = lines & scope.get(path, set())
        if len(changed) >= NEW_CLONE_SHARE * len(lines):
            found.update((path, line) for line in changed)
    return found


def scoped_duplication(report, scope):
    clones = json.loads(report.read_text(encoding="utf-8"))["duplicates"]
    total = sum(len(lines) for lines in scope.values())
    percent = 100.0 * len(new_duplicate_lines(clones, scope)) / total if total else 0.0
    verdict = "FAIL" if percent > DUP_LIMIT else "OK"
    reason = "new duplication is %.2f%% of the changed lines, above %g%%" % (percent, DUP_LIMIT)
    return Check(verdict, ["DUP_PERCENT_CHANGED: %.2f" % percent], reason if verdict == "FAIL" else "")


def check_duplication(names, largest_lines, scope=None):
    exe = shutil.which("jscpd")
    if exe is None:
        return Check("ERROR", [], "jscpd is not installed", "npm install -g jscpd")
    with tempfile.TemporaryDirectory() as out:
        reports = "console" if scope is None else "console,json"
        command = [exe, "--min-lines", str(MIN_LINES), "--min-tokens", str(MIN_TOKENS), "--reporters", reports]
        try:
            _code, text = run([*command, "--absolute", "--output", out, *names])
        except OSError as exc:
            return Check("ERROR", [], "could not run jscpd: %s" % exc)
        total = parse_jscpd_total(text)
        if scope is not None and total is not None and total["files"]:
            try:
                return scoped_duplication(Path(out) / "jscpd-report.json", scope)
            except (OSError, ValueError, KeyError) as exc:
                return Check("ERROR", [], "could not read the jscpd report: %s" % exc)
    verdict, reason = classify_duplication(total, largest_lines)
    details = []
    if total is not None:
        details = ["DUP_FILES: %d" % total["files"], "DUP_PERCENT: %.2f" % total["percent"]]
    return Check(verdict, details, reason)


def emit(status, lines, reasons, installs, code):
    print("STATUS: " + status)
    for line in lines:
        print(line)
    for reason in reasons:
        print("REASON: " + reason)
    for install in installs:
        print("INSTALL: " + install)
    return code


def read_scope(files, whole):
    """(changed lines per file or None for whole files, the line that says which)."""
    if whole:
        return None, "SCOPE: whole files (--all)"
    try:
        return diff_scope.changed_lines(files), "SCOPE: changed lines"
    except diff_scope.NoScope as exc:
        return None, "SCOPE: whole files (%s)" % exc


def overall(verdicts):
    for verdict, status, code in (("ERROR", "ERROR", 3), ("FAIL", "FAIL", 1), ("NOT_ANALYZED", "PARTIAL", 0)):
        if verdict in verdicts:
            return status, code
    return "OK", 0


def analyze(files, whole):
    names = [str(f) for f in files]
    scope, scope_line = read_scope(files, whole)
    complexity = check_complexity(names, scope)
    duplication = check_duplication(names, max(line_count(f) for f in files), scope)
    lines = [
        "FILES: %d" % len(files),
        scope_line,
        "COMPLEXITY: " + complexity.verdict,
        *complexity.details,
        "DUPLICATION: " + duplication.verdict,
        *duplication.details,
        "LIMITS: CCN %d, duplication %g%%, min block %d lines / %d tokens"
        % (CCN_LIMIT, DUP_LIMIT, MIN_LINES, MIN_TOKENS),
    ]
    reasons = [c.reason for c in (complexity, duplication) if c.reason]
    installs = [c.install for c in (complexity, duplication) if c.install]
    status, code = overall({complexity.verdict, duplication.verdict})
    return emit(status, lines, reasons, installs, code)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="changed files or folders")
    parser.add_argument("--all", action="store_true", help="judge whole files, not only the changed lines")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    files, missing = collect_files(args.paths)
    if missing:
        return emit("ERROR", [], ["path not found: " + ", ".join(missing)], [], 3)
    if not files:
        return emit("NOT_APPLICABLE", ["FILES: 0"], ["no supported source files in the given paths"], [], 0)
    return analyze(files, args.all)


if __name__ == "__main__":
    sys.exit(main())
