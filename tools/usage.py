#!/usr/bin/env python3
"""Summarize run-record usage (tokens, cost, duration) grouped by role and model.

    python tools/usage.py                         table, grouped by role + resolved_model
    python tools/usage.py --by-role                table, grouped by role only
    python tools/usage.py --format json            JSON array instead of a table
    python tools/usage.py --role code-reviewer      only that role (repeatable)
    python tools/usage.py --since 2026-01-01        only records from that date onward

Missing or null cost counts as 0; zero cost may mean unknown usage.
A line whose cost or duration is outside a sane range (MAX_COST, MAX_DURATION_MS)
is skipped as malformed and counted on stderr, so no total can overflow.
"""

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

DEFAULT_RUNS_DIR = Path(__file__).resolve().parent.parent / "execution" / "runner" / "runs"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
EXECUTION_STATES = ("success", "failure", "not_run")
COLUMNS = ["role", "resolved_model", "runs", "not_succeeded", "tokens", "cost", "duration_ms", "avg_duration_ms"]
TEXT_COLUMNS = {"role", "resolved_model"}
# Numbers above these limits are not real usage: such a line is malformed, so no sum or average overflows.
MAX_COST = 10**6
MAX_DURATION_MS = 10**12
MAX_TOKENS = 10**12


class UsageError(Exception):
    """A run record directory or file could not be read."""


def _since_type(value):
    try:
        if not DATE.fullmatch(value):
            raise ValueError("expected YYYY-MM-DD")
        datetime.date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"invalid date {value!r}: {error}") from error
    return value


def _parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs-dir", default=None, help="directory of *.jsonl run records (default: execution/runner/runs)")
    parser.add_argument("--by-role", action="store_true", help="group by role only, omitting resolved_model")
    parser.add_argument("--format", choices=["table", "json"], default="table", help="output format")
    parser.add_argument("--role", action="append", default=None, help="only this role (repeatable)")
    parser.add_argument("--since", type=_since_type, default=None, help="only records from this date onward (YYYY-MM-DD)")
    return parser.parse_args(argv)


def _in_range(value, limit):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= limit


def _valid_identity(obj):
    model = obj.get("resolved_model")
    return (
        isinstance(obj.get("role"), str)
        and (model is None or isinstance(model, str))
        and isinstance(obj.get("timestamp"), str)
    )


def _valid_status(obj):
    status = obj.get("status")
    return isinstance(status, dict) and status.get("execution") in EXECUTION_STATES


def _valid_numbers(obj):
    duration, tokens, cost = obj.get("duration_ms"), obj.get("tokens"), obj.get("cost")
    return (
        isinstance(duration, int)
        and _in_range(duration, MAX_DURATION_MS)
        and (tokens is None or isinstance(tokens, dict))
        and (cost is None or _in_range(cost, MAX_COST))
    )


def _valid_record(obj):
    """Just enough checking to aggregate safely (not record.check_record)."""
    return isinstance(obj, dict) and _valid_identity(obj) and _valid_status(obj) and _valid_numbers(obj)


def _token_total(tokens):
    total = tokens.get("total") if isinstance(tokens, dict) else None
    return total if isinstance(total, int) and _in_range(total, MAX_TOKENS) else 0


def _read_file(file):
    try:
        return file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise UsageError(f"error: cannot read {file}: {error}") from error


def _read_lines(text):
    """Parse one file's lines; return (valid records, skipped count). A blank line is ignored."""
    records, skipped = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            obj = None
        if _valid_record(obj):
            records.append(obj)
        else:
            skipped += 1
    return records, skipped


def _load_records(path):
    """Read every direct-child *.jsonl file in filename order; return (records, skipped count)."""
    if not path.is_dir():
        if path.exists():
            raise UsageError(f"error: {path} is not a directory")
        return [], 0
    try:
        files = sorted(entry for entry in path.iterdir() if entry.suffix == ".jsonl" and entry.is_file())
    except OSError as error:
        raise UsageError(f"error: cannot read directory {path}: {error}") from error
    records, skipped = [], 0
    for file in files:
        found, bad = _read_lines(_read_file(file))
        records += found
        skipped += bad
    return records, skipped


def _filter_records(records, roles, since):
    if roles:
        records = [record for record in records if record["role"] in set(roles)]
    if since:
        records = [record for record in records if record["timestamp"][:10] >= since]
    return records


def _aggregate(records, by_role):
    groups = {}
    for record in records:
        key = (record["role"], None if by_role else record.get("resolved_model"))
        group = groups.setdefault(key, dict.fromkeys(("runs", "not_succeeded", "tokens", "cost", "duration_ms"), 0))
        group["runs"] += 1
        group["not_succeeded"] += record["status"]["execution"] != "success"
        group["tokens"] += _token_total(record.get("tokens"))
        group["cost"] += record.get("cost") or 0
        group["duration_ms"] += record["duration_ms"]
    return [
        {"role": role, "resolved_model": model, **group, "avg_duration_ms": group["duration_ms"] / group["runs"]}
        for (role, model), group in groups.items()
    ]


def _sort_key(row):
    model = row["resolved_model"]
    return (-row["cost"], row["role"], (0, "") if model is None else (1, model))


def _columns(by_role):
    return [column for column in COLUMNS if not (by_role and column == "resolved_model")]


def _cell(row, column):
    return "-" if row[column] is None else str(row[column])


def _render_table(rows, columns):
    data = [columns] + [[_cell(row, column) for column in columns] for row in rows]
    widths = [max(len(line[index]) for line in data) for index in range(len(columns))]
    lines = [
        "  ".join(
            cell.ljust(width) if column in TEXT_COLUMNS else cell.rjust(width)
            for column, cell, width in zip(columns, line, widths)
        ).rstrip()
        for line in data
    ]
    return "\n".join(lines)


def main(argv=None):
    args = _parse_args(argv)
    runs_dir = Path(args.runs_dir) if args.runs_dir is not None else DEFAULT_RUNS_DIR
    try:
        records, skipped = _load_records(runs_dir)
    except UsageError as error:
        print(error, file=sys.stderr)
        return 2
    rows = sorted(_aggregate(_filter_records(records, args.role, args.since), args.by_role), key=_sort_key)
    columns = _columns(args.by_role)
    if skipped:
        print(f"Skipped {skipped} malformed run record line(s).", file=sys.stderr)
    if not rows:
        print("[]" if args.format == "json" else f"No run records found in {runs_dir}.")
        return 0
    if args.format == "json":
        print(json.dumps([{column: row[column] for column in columns} for row in rows]))
    else:
        print(_render_table(rows, columns))
    return 0


if __name__ == "__main__":
    sys.exit(main())
