#!/usr/bin/env python3
"""Run JFrog Xray for a repository that configured it (DEC-062).

.ai-framework.json: {"xray": {"url": "https://artifactory.<company>.co.il/", "watches": ["<watch>"]}}
STATUS: WAIVED (not configured), PASS, VIOLATIONS or ERROR. A configured scan that cannot run is never waived.
The access token stays in the JFrog CLI's own configuration (`jf c add`); this script never reads it.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

EXIT = {"WAIVED": 0, "PASS": 0, "VIOLATIONS": 1, "ERROR": 2}
VIOLATIONS = ("securityViolations", "licensesViolations", "operationalRiskViolations")


class ScanError(Exception):
    pass


def xray_block(path: Path) -> tuple:
    try:
        xray = json.loads(path.read_text(encoding="utf-8")).get("xray") or {}
        return str(xray.get("url") or "").strip(), xray.get("watches") or []
    except (OSError, ValueError, AttributeError) as error:
        raise ScanError(f"cannot read .ai-framework.json: {error}") from None


def settings(repo: Path):
    """(url, watches), or None when any field is missing or empty."""
    path = repo / ".ai-framework.json"
    url, watches = xray_block(path) if path.exists() else ("", [])
    if not isinstance(watches, list):
        raise ScanError("xray.watches must be a list of watch names")
    names = [str(w).strip() for w in watches]
    return (url, names) if url and names and all(names) else None


def normal(url: str) -> str:
    return url.strip().rstrip("/").lower()


def run(command: list, repo: Path):
    try:
        return subprocess.run(command, cwd=repo, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=900, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ScanError(f"jf did not run: {type(error).__name__}") from None


def server_id(jf: str, url: str, repo: Path) -> str:
    """The saved JFrog CLI server with this URL. `config show` masks secrets."""
    shown = run([jf, "config", "show"], repo)
    text = shown.stdout + shown.stderr
    for block in re.split(r"(?=Server ID:)", text):
        found = re.search(r"Server ID:\s*(\S+)", block)
        address = re.search(r"JFrog Platform URL:\s*(\S+)", block)
        if found and address and normal(address.group(1)) == normal(url):
            return found.group(1)
    raise ScanError("no JFrog CLI server has the configured url; run `jf c add` yourself")


def describe(row: dict) -> str:
    cves = ", ".join(c.get("id", "") for c in row.get("cves") or []) or row.get("licenseKey") or "no CVE"
    direct = ", ".join(f"{c.get('name')} {c.get('version')}" for c in row.get("components") or [])
    fixed = ", ".join(row.get("fixedVersions") or []) or "none listed"
    return (f"- {row.get('impactedPackageName')} {row.get('impactedPackageVersion')} | {row.get('severity')} | "
            f"{cves} | fixed in: {fixed} | brought by: {direct or 'itself'}")


def parse(output: str) -> list:
    try:
        data = json.loads(output[output.index("{"):output.rindex("}") + 1])
    except ValueError:
        raise ScanError("jf returned no readable result") from None
    if data.get("errors") or not any(key in data for key in (*VIOLATIONS, "vulnerabilities")):
        raise ScanError("jf reported an incomplete scan")
    return [describe(row) for key in VIOLATIONS for row in data.get(key) or []]


def scan(repo: Path) -> tuple:
    configured = settings(repo)
    if not configured:
        return "WAIVED", ["Xray: waived (not configured)"]
    url, watches = configured
    jf = shutil.which("jf")
    if not jf:
        raise ScanError("the JFrog CLI (jf) is not installed")
    result = run([jf, "audit", "--server-id", server_id(jf, url, repo), "--watches", ",".join(watches),
                  "--format", "simple-json"], repo)
    if result.returncode not in (0, 3):
        last = " ".join(result.stderr.strip().splitlines()[-3:])
        raise ScanError("jf audit failed: " + re.sub(r"[\w.=-]{30,}", "***", last))
    rows = parse(result.stdout)
    return ("VIOLATIONS" if rows else "PASS"), rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    repo = parser.parse_args(argv).repo
    try:
        status, lines = scan(repo)
    except ScanError as error:
        status, lines = "ERROR", [str(error)]
    print(f"STATUS: {status}", *lines, sep="\n")
    return EXIT[status]


if __name__ == "__main__":
    sys.exit(main())
