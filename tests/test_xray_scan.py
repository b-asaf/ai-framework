"""DEC-062: an unconfigured scan is waived, a configured one is never waived silently."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("xray_scan", REPO / "scripts" / "xray-scan.py")
xray = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(xray)

SERVERS = "Server ID:\t\tother\nJFrog Platform URL:\thttps://other.example/\n" \
          "Server ID:\t\tmine\nJFrog Platform URL:\thttps://mine.example/\n"
CONFIG = {"url": "https://mine.example", "watches": ["one", "two"]}
ROW = {"impactedPackageName": "left-pad", "impactedPackageVersion": "1.0.0", "severity": "High"}


def reply(stdout="", code=0):
    return SimpleNamespace(stdout=stdout, stderr="", returncode=code)


class XrayScanTest(unittest.TestCase):
    def scan(self, config, audit=None, jf="jf"):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / ".ai-framework.json").write_text(json.dumps({"xray": config}), encoding="utf-8")
            with mock.patch.object(xray.shutil, "which", return_value=jf), \
                    mock.patch.object(xray, "run", side_effect=[reply(SERVERS), audit]) as run:
                try:
                    return xray.scan(Path(folder))[0], run.call_args_list
                except xray.ScanError:
                    return "ERROR", run.call_args_list

    def test_any_empty_field_waives_without_calling_jf(self):
        for config in (None, {}, {"url": "", "watches": ["one"]}, {"url": "u", "watches": []},
                       {"url": "u", "watches": [""]}):
            with self.subTest(config=config):
                self.assertEqual(self.scan(config), ("WAIVED", []))

    def test_the_matching_server_and_the_watches_are_used(self):
        status, calls = self.scan(CONFIG, reply(json.dumps({"securityViolations": []})))
        self.assertEqual(status, "PASS")
        self.assertEqual(calls[1].args[0][1:6], ["audit", "--server-id", "mine", "--watches", "one,two"])

    def test_violations_block(self):
        self.assertEqual(self.scan(CONFIG, reply(json.dumps({"securityViolations": [ROW]}), 3))[0], "VIOLATIONS")

    def test_a_configured_scan_that_cannot_run_is_an_error(self):
        self.assertEqual(self.scan(CONFIG, jf=None)[0], "ERROR")
        self.assertEqual(self.scan({"url": "https://nowhere", "watches": ["one"]})[0], "ERROR")
        self.assertEqual(self.scan(CONFIG, reply("", 1))[0], "ERROR")
        self.assertEqual(self.scan(CONFIG, reply("{}"))[0], "ERROR")


if __name__ == "__main__":
    unittest.main()
