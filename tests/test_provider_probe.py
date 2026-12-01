import importlib.util
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("provider_access", REPO / "scripts" / "provider-access.py")
pa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pa)
TOKEN = "tok-SECRET-123"
ADO = "https://org@dev.azure.com/org/proj/_git/repo"
ROUTES = [
    ("projects/proj?includeCapabilities=true", (200, {"capabilities": {"processTemplate": {"templateName": "Agile"}}})),
    ("projects?$top=1", (200, {"value": []})),
    ("/proj/_apis/wit/workitemtypes",
     (200, {"value": [{"name": "Bug", "states": [{"name": "New"}, {"name": "Active"}]}, {"name": "Task"}]})),
    ("/wit/workitems/12", (200, {"fields": {"System.WorkItemType": "Bug", "System.State": "Active"}})),
    ("/pullrequests?searchCriteria", (200, {"value": [{"pullRequestId": 7}]})),
    ("/pullrequests/7/threads", (200, {"value": [{}, {}]})),
]


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)


class Router:
    """Stands in for get_json: the first route whose text is in the URL answers; anything else is a 404."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, url, headers):
        self.calls.append(url)
        for part, answer in self.routes:
            if part in url:
                return answer
        return 404, {}


class ProbeCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        git(self.repo, "init", "-q", "--template=", "-b", "main")
        git(self.repo, "remote", "add", "origin", ADO)

    def probe(self, routes=ROUTES, env=None, extra=()):
        router = Router(routes)
        out = StringIO()
        env = {"ADO_PAT": TOKEN} if env is None else env
        with mock.patch.object(pa, "get_json", router), redirect_stdout(out):
            code = pa.main(["probe", "--repo", str(self.repo), *extra], env)
        return code, out.getvalue().splitlines(), router


class WhatTheProbeReports(ProbeCase):
    def test_version_template_types_and_threads(self):
        code, lines, router = self.probe()
        self.assertEqual(code, 0, lines)
        for expected in ("STATUS: OK", "API_VERSION: 7.1", "PROCESS_TEMPLATE: Agile",
                         "WORKITEM_TYPE: Bug | states: New, Active", "WORKITEM_TYPE: Task | states: not listed",
                         "THREADS_ON_ONE_PR: 2"):
            with self.subTest(line=expected):
                self.assertIn(expected, lines)
        self.assertTrue(any(line.startswith("WRITE_SCOPES: not verified") for line in lines))
        self.assertTrue(all(url.startswith("https://dev.azure.com/org/") for url in router.calls))

    def test_the_version_walk_stops_at_the_first_that_answers(self):
        rejected = ("projects?$top=1&api-version=7.1", (400, {"message": "The requested version is not supported"}))
        code, lines, _ = self.probe([rejected] + ROUTES)
        self.assertEqual(code, 0, lines)
        self.assertIn("API_VERSION: 7.0", lines)

    def test_one_work_item_can_be_read(self):
        code, lines, router = self.probe(extra=("--work-item", "12"))
        self.assertEqual(code, 0, lines)
        self.assertIn("WORK_ITEM: Bug, state Active", lines)
        self.assertTrue(any("/_apis/wit/workitems/12?fields=" in url for url in router.calls))

    def test_a_failing_step_does_not_hide_the_others(self):
        code, lines, _ = self.probe([("/wit/workitemtypes", (403, {}))] + ROUTES)
        self.assertEqual(code, 0, lines)
        self.assertIn("CALL workitemtypes: HTTP 403", lines)
        self.assertIn("THREADS_ON_ONE_PR: 2", lines)

    def test_a_repository_without_pull_requests_is_reported(self):
        _, lines, _ = self.probe([("/pullrequests?searchCriteria", (200, {"value": []}))] + ROUTES)
        self.assertTrue(any(line.startswith("PULL_REQUEST: none found") for line in lines))


class WhenTheProbeCannotRun(ProbeCase):
    def test_without_a_token_nothing_is_called(self):
        code, lines, router = self.probe(env={})
        self.assertEqual(code, 1)
        self.assertIn("STATUS: NO_TOKEN", lines)
        self.assertEqual(router.calls, [])

    def test_a_rejected_token_is_never_printed(self):
        code, lines, _ = self.probe([("projects?$top=1", (401, {"message": TOKEN}))])
        self.assertEqual(code, 1)
        self.assertIn("STATUS: TOKEN_REJECTED", lines)
        self.assertNotIn(TOKEN, "\n".join(lines))

    def test_other_providers_are_not_built_yet(self):
        git(self.repo, "remote", "set-url", "origin", "https://github.com/o/r.git")
        code, lines, router = self.probe(env={"GITHUB_TOKEN": TOKEN})
        self.assertEqual(code, 2)
        self.assertIn("STATUS: ERROR", lines)
        self.assertTrue(any("Azure DevOps only" in line for line in lines))
        self.assertEqual(router.calls, [])

    def test_a_url_without_a_repository_is_an_error(self):
        code, lines, router = self.probe(extra=("--url", "https://dev.azure.com/org/proj/_workitems/edit/5"))
        self.assertEqual(code, 2)
        self.assertTrue(any("probe needs the remote" in line for line in lines))
        self.assertEqual(router.calls, [])


if __name__ == "__main__":
    unittest.main()
