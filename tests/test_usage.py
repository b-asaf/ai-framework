import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import usage  # noqa: E402


def record(role="code-reviewer", resolved_model="m/one", timestamp="2026-01-02T10:00:00Z",
           execution="success", duration_ms=100, tokens=None, cost=None):
    return {
        "role": role,
        "resolved_model": resolved_model,
        "timestamp": timestamp,
        "status": {"execution": execution, "artifact": "not_run", "workflow": "not_run"},
        "duration_ms": duration_ms,
        "tokens": tokens,
        "cost": cost,
    }


def write_lines(directory, name, lines):
    path = Path(directory) / name
    path.write_text("\n".join(json.dumps(line) if not isinstance(line, str) else line for line in lines) + "\n", encoding="utf-8")
    return path


class Usage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.runs = Path(self.tmp.name) / "runs"

    def run_cli(self, extra=()):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = usage.main(["--runs-dir", str(self.runs), *extra])
        return code, out.getvalue(), err.getvalue()

    def write(self, name, *lines):
        self.runs.mkdir(parents=True, exist_ok=True)
        return write_lines(self.runs, name, lines)

    def test_missing_or_empty_dir_reports_empty_and_creates_nothing(self):
        for fmt, expected in (("table", f"No run records found in {self.runs}.\n"), ("json", "[]\n")):
            with self.subTest(fmt=fmt):
                code, out, err = self.run_cli(["--format", fmt])
                self.assertEqual((code, out, err), (0, expected, ""))
                self.assertFalse(self.runs.exists())
        self.runs.mkdir()
        code, out, _ = self.run_cli(["--format", "json"])
        self.assertEqual((code, out), (0, "[]\n"))

    def test_grouping_default_and_by_role(self):
        self.write("a.jsonl", record(role="qa", resolved_model="m/a"), record(role="qa", resolved_model="m/b"),
                    record(role="dev", resolved_model="m/a"))
        _, out, _ = self.run_cli(["--format", "json"])
        rows = json.loads(out)
        self.assertEqual({(r["role"], r["resolved_model"], r["runs"]) for r in rows},
                          {("qa", "m/a", 1), ("qa", "m/b", 1), ("dev", "m/a", 1)})
        _, out, _ = self.run_cli(["--format", "json", "--by-role"])
        rows = json.loads(out)
        self.assertEqual({(r["role"], r["runs"]) for r in rows}, {("qa", 2), ("dev", 1)})
        self.assertNotIn("resolved_model", rows[0])

    def test_aggregation_across_files_and_avg_duration(self):
        self.write("1.jsonl", record(duration_ms=100), record(duration_ms=300))
        self.write("2.jsonl", record(duration_ms=200))
        _, out, _ = self.run_cli(["--format", "json"])
        row = json.loads(out)[0]
        self.assertEqual((row["runs"], row["duration_ms"], row["avg_duration_ms"]), (3, 600, 200.0))

    def test_not_succeeded_counts_failure_and_not_run_but_not_success(self):
        self.write("a.jsonl", record(execution="success"), record(execution="failure"), record(execution="not_run"))
        row = json.loads(self.run_cli(["--format", "json"])[1])[0]
        self.assertEqual((row["runs"], row["not_succeeded"]), (3, 2))

    def test_token_normalization_and_breakdown_ignored(self):
        cases = [None, {}, {"total": None}, {"total": 1.5}, {"total": "9"}, {"total": True}, {"total": float("nan")}, {"total": -5}]
        self.write("a.jsonl", *(record(tokens=case) for case in cases))
        self.write("b.jsonl", record(tokens={"total": 10, "input": 999}))
        row = json.loads(self.run_cli(["--format", "json"])[1])[0]
        self.assertEqual(row["tokens"], 10)

    def test_cost_normalization(self):
        self.write("a.jsonl", record(role="x", resolved_model="m", cost=None), record(role="x", resolved_model="m", cost=None))
        self.write("b.jsonl", record(role="y", resolved_model="m", cost=None), record(role="y", resolved_model="m", cost=2.5))
        self.write("c.jsonl", record(role="z", resolved_model="m", cost=0))
        rows = {r["role"]: r["cost"] for r in json.loads(self.run_cli(["--format", "json"])[1])}
        self.assertEqual(rows, {"x": 0, "y": 2.5, "z": 0})

    def test_ordering_by_cost_desc_role_and_null_safe_model(self):
        self.write(
            "a.jsonl",
            record(role="b", resolved_model="m", cost=5),
            record(role="a", resolved_model="m", cost=5),
            record(role="a", resolved_model=None, cost=5),
            record(role="a", resolved_model="z", cost=1),
        )
        rows = json.loads(self.run_cli(["--format", "json"])[1])
        order = [(r["role"], r["resolved_model"]) for r in rows]
        self.assertEqual(order, [("a", None), ("a", "m"), ("b", "m"), ("a", "z")])

    def test_null_model_group_rendering(self):
        self.write("a.jsonl", record(resolved_model=None))
        _, out, _ = self.run_cli(["--format", "json"])
        self.assertIsNone(json.loads(out)[0]["resolved_model"])
        _, out, _ = self.run_cli([])
        self.assertIn(" - ", out)

    def test_table_and_json_share_the_same_rows(self):
        self.write("a.jsonl", record(role="qa", resolved_model="m/a", cost=3), record(role="dev", resolved_model="m/b", cost=1))
        _, table, _ = self.run_cli([])
        _, as_json, _ = self.run_cli(["--format", "json"])
        rows = json.loads(as_json)
        lines = table.splitlines()
        expected_header = ["role", "resolved_model", "runs", "not_succeeded", "tokens", "cost", "duration_ms", "avg_duration_ms"]
        self.assertEqual(lines[0].split(), expected_header)
        self.assertEqual(len(lines), len(rows) + 1)
        for row, line in zip(rows, lines[1:]):
            cells = line.split()
            self.assertEqual(cells[0], row["role"])
            self.assertEqual(cells[1], row["resolved_model"])
            self.assertEqual([int(cells[2]), int(cells[3]), int(cells[4])], [row["runs"], row["not_succeeded"], row["tokens"]])
            self.assertEqual([float(cells[5]), int(cells[6]), float(cells[7])], [row["cost"], row["duration_ms"], row["avg_duration_ms"]])

    def test_filters(self):
        self.write(
            "a.jsonl",
            record(role="qa", timestamp="2026-01-01T00:00:00Z"),
            record(role="dev", timestamp="2026-01-05T00:00:00Z"),
        )
        with self.subTest("repeatable role"):
            rows = json.loads(self.run_cli(["--format", "json", "--role", "qa", "--role", "dev"])[1])
            self.assertEqual(len(rows), 2)
        with self.subTest("unknown role"):
            _, out, _ = self.run_cli(["--format", "json", "--role", "nobody"])
            self.assertEqual(out, "[]\n")
        with self.subTest("since before"):
            rows = json.loads(self.run_cli(["--format", "json", "--since", "2025-12-31"])[1])
            self.assertEqual(len(rows), 2)
        with self.subTest("since on"):
            rows = json.loads(self.run_cli(["--format", "json", "--since", "2026-01-05"])[1])
            self.assertEqual(len(rows), 1)
        with self.subTest("since after"):
            self.assertEqual(self.run_cli(["--format", "json", "--since", "2026-02-01"])[1], "[]\n")
        with self.subTest("combined"):
            rows = json.loads(self.run_cli(["--format", "json", "--role", "qa", "--since", "2026-01-01"])[1])
            self.assertEqual(len(rows), 1)

    def test_malformed_lines_counted_and_valid_lines_survive(self):
        good = json.dumps(record())
        bad_json = "{not json"
        bad_fields = json.dumps({"role": "qa"})
        self.write("a.jsonl", "", bad_json, bad_fields, good)
        code, out, err = self.run_cli(["--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)), 1)
        self.assertIn("Skipped 2 malformed run record line(s).", err)
        self.assertNotIn("Skipped", out)

    def test_invalid_format_and_date_exit_2(self):
        for extra in (["--format", "xml"], ["--since", "01-01-2026"], ["--since", "2026-02-30"]):
            with self.subTest(extra=extra):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as caught:
                        usage.main(["--runs-dir", str(self.runs), *extra])
                self.assertEqual(caught.exception.code, 2)

    def test_read_failure_exits_2_with_no_partial_stdout(self):
        self.runs.mkdir()
        file_path = self.runs / "bad.jsonl"
        file_path.write_bytes(b"\xff\xfe\x00\x01")
        code, out, err = self.run_cli(["--format", "json"])
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.strip())

    def test_runs_dir_naming_a_file_exits_2(self):
        self.runs.parent.mkdir(parents=True, exist_ok=True)
        file_as_dir = self.runs.parent / "not-a-dir"
        file_as_dir.write_text("x", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = usage.main(["--runs-dir", str(file_as_dir)])
        self.assertEqual((code, out.getvalue()), (2, ""))

    def test_default_runs_dir_is_the_repo_runs_folder_and_main_reads_it(self):
        self.assertEqual(usage.DEFAULT_RUNS_DIR, REPO / "execution" / "runner" / "runs")
        self.write("a.jsonl", record(role="from-default"))
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(usage, "DEFAULT_RUNS_DIR", self.runs):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = usage.main(["--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual([row["role"] for row in json.loads(out.getvalue())], ["from-default"])

    def test_numbers_outside_the_allowed_range_make_a_line_malformed(self):
        bad = [
            {"cost": 1e308}, {"cost": 10**400}, {"cost": -1}, {"cost": float("nan")}, {"cost": float("inf")},
            {"cost": True}, {"cost": "1"},
            {"duration_ms": 10**400}, {"duration_ms": -1}, {"duration_ms": 1.5}, {"duration_ms": True},
        ]
        self.write("a.jsonl", record(role="ok", cost=1), *(record(**fields) for fields in bad))
        code, out, err = self.run_cli(["--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual([row["role"] for row in json.loads(out)], ["ok"])
        self.assertIn(f"Skipped {len(bad)} malformed run record line(s).", err)

    def test_known_run_fixture_matches_the_adapter(self):
        from execution.runner import opencode_adapter

        fixture = REPO / "tests" / "fixtures" / "opencode-run" / "review.jsonl"
        events = opencode_adapter.parse_events(fixture.read_text(encoding="utf-8"))
        built = record(role="code-reviewer", resolved_model="m/one", timestamp="2026-01-01T00:00:00Z",
                        execution="success", duration_ms=1000, tokens=events.tokens, cost=events.cost)
        self.write("2026-01-01.jsonl", built)
        rows_json = json.loads(self.run_cli(["--format", "json"])[1])
        self.assertEqual(len(rows_json), 1)
        self.assertEqual(rows_json[0]["tokens"], 9161)
        self.assertEqual(rows_json[0]["cost"], 0.01213675)
        self.assertEqual(rows_json[0]["runs"], 1)
        _, table, _ = self.run_cli([])
        self.assertIn("9161", table)
        self.assertIn("0.01213675", table)


if __name__ == "__main__":
    unittest.main()
