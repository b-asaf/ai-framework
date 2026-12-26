"""Which lines of the given files this branch changed, for static-analysis.py (improvement item 3).

The base is the one the diff-size gate uses: diffBaseBranch, else origin/HEAD. A file that git does not
track yet counts as changed from the first line to the last.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", re.M)


class NoScope(Exception):
    """The changed lines cannot be told, so whole files are analyzed."""


def _gate():
    """The push gate's config and base functions, found the way diff-size-check.py finds them."""
    path = Path(__file__).resolve().parent / "diff-size-check.py"
    spec = importlib.util.spec_from_file_location("diff_size_check", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        sys.path.insert(0, str(module.find_framework_root()))
    except module.CheckError as error:
        raise NoScope(str(error)) from error
    from execution.verification import run
    from execution.verification.checks import diff_size
    from execution.verification.git_runner import run_git

    return run, diff_size, run_git


def hunk_lines(diff_text):
    lines = set()
    for start, count in HUNK.findall(diff_text):
        lines.update(range(int(start), int(start) + int(count or 1)))
    return lines


def changed_lines(files, cwd="."):
    """{resolved file: set of changed line numbers} against the merge base of HEAD and the base branch."""
    gate, diff_size, run_git = _gate()

    def git(args, where=cwd):
        return run_git(args, cwd=str(where), error=diff_size.DiffSizeError)

    try:
        root = Path(git(["rev-parse", "--show-toplevel"]).strip()).resolve()
        config, problem = gate._read_config(root)
        if problem:
            raise NoScope(problem["reason"])
        base = diff_size.read_base(config, run_git=lambda args: git(args, root))
        start = git(["merge-base", "HEAD", base], root).strip()
        return {path.resolve(): _lines_of(path.resolve(), start, root, git) for path in files}
    except (diff_size.DiffSizeError, json.JSONDecodeError) as error:
        raise NoScope(str(error)) from error


def _lines_of(path, start, root, git):
    if not path.is_relative_to(root) or git(["ls-files", "--others", "--", str(path)], root).strip():
        return set(range(1, len(path.read_text(encoding="utf-8", errors="replace").splitlines()) + 1))
    return hunk_lines(git(["diff", "-U0", "--no-color", "--no-ext-diff", start, "--", str(path)], root))
