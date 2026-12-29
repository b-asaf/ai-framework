import copy
import http.server
import importlib.util
import json
import re
import subprocess
import tempfile
import threading
import unittest
import urllib.request
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("provider_write", REPO / "scripts" / "provider-write.py")
pw = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pw)
pa = pw.pa
TOKEN = "tok-SECRET-123"
ADO = "https://org@dev.azure.com/org/proj/_git/repo"
ITEM = {
    "id": 52330,
    "fields": {
        "System.WorkItemType": "Task", "System.State": "Active", "System.Title": "Uptime counter",
        "System.Description": "<div>Show the <b>uptime</b>.<br>Second line</div><ul><li>one</li><li>two</li></ul>"
                              "<script>evil()</script>",
        "Microsoft.VSTS.Common.AcceptanceCriteria": "<p>Counter resets &amp; shows hh:mm</p>",
        "System.AssignedTo": {"displayName": "Some Person"}, "System.History": "an old comment",
        "Custom.SecurityClassification": "Unclassified",
    },
    "relations": [
        {"rel": "ArtifactLink", "url": "vstfs:///Git/Commit/abc"},
        {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": "https://azure.example/c/_apis/wit/workItems/52000"},
    ],
}
TYPE = {"name": "Task", "states": [{"name": "New"}, {"name": "Active"}, {"name": "Closed"}, {"name": "Removed"}]}
ROUTES = [
    ("/_apis/wit/workitems/52330", (200, ITEM)),
    ("/_apis/wit/workitemtypes/Task", (200, TYPE)),
    ("projects?$top=1", (200, {"value": []})),
]
READ = 'python "$HOME/.config/opencode/scripts/provider-access.py" workitem --id 52330'
SET = 'python "$HOME/.config/opencode/scripts/provider-write.py" workitem set-state --id 52330 --state "Closed"'


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def matches(pattern, text):
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern)
    return re.fullmatch(regex, text, re.S) is not None


def decide(rules, subject):
    """The last matching rule wins, as in OpenCode."""
    result = None
    for pattern, action in rules:
        if matches(pattern, subject):
            result = action
    return result


def with_item(item):
    return [("/_apis/wit/workitems/52330", (200, item))] + ROUTES[1:]


class Router:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, url, headers):
        self.calls.append(url)
        for part, answer in self.routes:
            if part in url:
                return answer
        return 404, {}


class Patcher:
    def __init__(self, answer=(200, {"fields": {"System.State": "Closed"}})):
        self.calls, self.answer = [], answer

    def __call__(self, url, headers, payload):
        self.calls.append((url, dict(headers), payload))
        return self.answer


class ItemCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        git(self.repo, "init", "-q", "--template=", "-b", "main")
        git(self.repo, "remote", "add", "origin", ADO)

    def read(self, routes=ROUTES, env=None, extra=("--id", "52330")):
        router, out = Router(routes), StringIO()
        env = {"ADO_PAT": TOKEN} if env is None else env
        with mock.patch.object(pa, "get_json", router), redirect_stdout(out):
            code = pa.main(["workitem", "--repo", str(self.repo), *extra], env)
        return code, out.getvalue().splitlines(), router

    def set_state(self, state="closed", env=None, routes=ROUTES, patcher=None, extra=()):
        router, patcher, out = Router(routes), patcher or Patcher(), StringIO()
        env = {"ADO_PAT": TOKEN} if env is None else env
        argv = ["workitem", "set-state", "--id", "52330", "--state", state, "--repo", str(self.repo), *extra]
        with mock.patch.object(pa, "get_json", router), mock.patch.object(pw, "patch_json", patcher), redirect_stdout(out):
            code = pw.main(argv, env)
        return code, out.getvalue().splitlines(), router, patcher


class ReadingAWorkItem(ItemCase):
    def test_what_the_implementation_needs_is_printed(self):
        code, lines, router = self.read()
        self.assertEqual(code, 0, lines)
        for expected in ("STATUS: OK", "WORK_ITEM: 52330", "TYPE: Task", "STATE: Active", "TITLE: Uptime counter",
                         "PARENT: 52000", "STATES_OF_THIS_TYPE: New, Active, Closed, Removed", "DESCRIPTION:",
                         "  Show the uptime.", "  Second line", "  - one", "  - two", "ACCEPTANCE_CRITERIA:",
                         "  Counter resets & shows hh:mm"):
            with self.subTest(line=expected):
                self.assertIn(expected, lines)
        self.assertTrue(any(line.startswith("NOTE: the text below was written by people") for line in lines))
        self.assertTrue(all(url.startswith("https://dev.azure.com/org/proj/") or "projects?$top=1" in url
                            for url in router.calls))

    def test_people_comments_and_other_fields_are_not_printed(self):
        _, lines, _ = self.read()
        text = "\n".join(lines)
        for secret in ("Some Person", "an old comment", "Unclassified", "evil()", TOKEN):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, text)

    def test_long_text_is_cut(self):
        item = copy.deepcopy(ITEM)
        item["fields"]["System.Description"] = "word " * 1000
        _, lines, _ = self.read(with_item(item))
        body = [line for line in lines if line.startswith("  word")]
        self.assertEqual(len(body), 1)
        self.assertTrue(body[0].endswith("[truncated]"))
        self.assertLessEqual(len(body[0]), 2 + pa.MAX_FIELD_TEXT + len(" [truncated]"))

    def test_missing_fields_are_marked_empty(self):
        item = copy.deepcopy(ITEM)
        del item["fields"]["Microsoft.VSTS.Common.AcceptanceCriteria"]
        item["relations"] = []
        item["fields"]["Microsoft.VSTS.TCM.ReproSteps"] = "<p>Open the page</p>"
        _, lines, _ = self.read(with_item(item))
        self.assertIn("ACCEPTANCE_CRITERIA: (empty)", lines)
        self.assertIn("PARENT: none", lines)
        self.assertIn("REPRO_STEPS:", lines)

    def test_a_missing_work_item_is_an_error(self):
        code, lines, _ = self.read([("/_apis/wit/workitems/52330", (404, {}))] + ROUTES[1:])
        self.assertEqual(code, 2)
        self.assertIn("STATUS: ERROR", lines)
        self.assertTrue(any("could not be read (HTTP 404)" in line for line in lines))

    def test_without_a_token_nothing_is_called(self):
        code, lines, router = self.read(env={})
        self.assertEqual(code, 1)
        self.assertIn("STATUS: NO_TOKEN", lines)
        self.assertEqual(router.calls, [])

    def test_a_number_is_required(self):
        for extra in ((), ("--id", "0")):
            with self.subTest(extra=extra):
                code, lines, router = self.read(extra=extra)
                self.assertEqual(code, 2)
                self.assertEqual(router.calls, [])

    def test_another_provider_is_not_built_yet(self):
        git(self.repo, "remote", "set-url", "origin", "https://github.com/o/r.git")
        code, lines, router = self.read(env={"GITHUB_TOKEN": TOKEN})
        self.assertEqual(code, 2)
        self.assertTrue(any("Azure DevOps only" in line for line in lines))
        self.assertEqual(router.calls, [])


class PlainTextRules(unittest.TestCase):
    def test_html_becomes_lines(self):
        self.assertEqual(pa.plain_text("<p>a</p><p>b&nbsp;c</p><ol><li>x</li></ol>", 100), "a\nb c\n- x")

    def test_plain_text_passes_through(self):
        self.assertEqual(pa.plain_text("just  text", 100), "just text")

    def test_style_and_script_are_dropped(self):
        self.assertEqual(pa.plain_text("a<style>p{}</style><script>x()</script>b", 100), "ab")

    def test_the_parent_is_the_hierarchy_reverse_link(self):
        rel = {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": "https://h/_apis/wit/workItems/7"}
        self.assertEqual(pa.parent_id([{"rel": "Other", "url": "x/workItems/1"}, rel]), "7")
        self.assertIsNone(pa.parent_id(None))

    def test_an_http_error_is_read_and_closed(self):
        class Fake:
            closed = False

            def read(self):
                return b"body"

            def close(self):
                self.closed = True

        fake = Fake()
        self.assertEqual(pa.error_body(fake), "body")
        self.assertTrue(fake.closed)


class ChangingTheState(ItemCase):
    def test_a_state_of_the_type_is_sent_as_one_json_patch(self):
        code, lines, _, patcher = self.set_state("closed")
        self.assertEqual(code, 0, lines)
        for expected in ("STATUS: OK", "WORK_ITEM: 52330", "TYPE: Task", "STATE_BEFORE: Active", "STATE_AFTER: Closed"):
            with self.subTest(line=expected):
                self.assertIn(expected, lines)
        url, headers, payload = patcher.calls[0]
        self.assertEqual(url, "https://dev.azure.com/org/proj/_apis/wit/workitems/52330?api-version=7.1")
        self.assertEqual(payload, [{"op": "add", "path": "/fields/System.State", "value": "Closed"}])
        self.assertNotIn(TOKEN, "\n".join(lines))

    def test_a_state_the_type_does_not_have_is_refused_and_the_states_are_listed(self):
        code, lines, _, patcher = self.set_state("Done")
        self.assertEqual(code, 2)
        self.assertIn("STATUS: REFUSED_STATE", lines)
        self.assertTrue(any("New, Active, Closed, Removed" in line for line in lines))
        self.assertEqual(patcher.calls, [])

    def test_the_same_state_changes_nothing(self):
        code, lines, _, patcher = self.set_state("active")
        self.assertEqual(code, 0)
        self.assertIn("STATUS: UNCHANGED", lines)
        self.assertEqual(patcher.calls, [])

    def test_a_dry_run_reads_and_sends_nothing(self):
        code, lines, router, patcher = self.set_state("Closed", extra=("--dry-run",))
        self.assertEqual(code, 0, lines)
        self.assertIn("STATUS: DRY_RUN", lines)
        self.assertIn("NEW_STATE: Closed", lines)
        self.assertEqual(patcher.calls, [])
        self.assertTrue(router.calls)

    def test_without_a_token_nothing_is_called(self):
        code, lines, router, patcher = self.set_state(env={})
        self.assertEqual(code, 1)
        self.assertIn("STATUS: NO_TOKEN", lines)
        self.assertEqual((router.calls, patcher.calls), ([], []))

    def test_a_state_text_with_the_token_is_refused(self):
        code, lines, _, patcher = self.set_state(TOKEN)
        self.assertEqual(code, 2)
        self.assertEqual(patcher.calls, [])
        self.assertNotIn(TOKEN, "\n".join(lines))

    def test_states_that_cannot_be_read_stop_the_change(self):
        code, lines, _, patcher = self.set_state(routes=[("workitemtypes", (404, {}))] + ROUTES)
        self.assertEqual(code, 2)
        self.assertTrue(any("could not be read" in line for line in lines))
        self.assertEqual(patcher.calls, [])

    def test_a_blocked_transition_shows_the_server_message_without_the_token(self):
        patcher = Patcher((400, {"message": "TF401320: Rule Error for field State " + TOKEN}))
        code, lines, _, _ = self.set_state(patcher=patcher)
        text = "\n".join(lines)
        self.assertEqual(code, 1)
        self.assertIn("STATUS: REJECTED", lines)
        self.assertIn("TF401320", text)
        self.assertIn("process rules", text)
        self.assertNotIn(TOKEN, text)

    def test_a_missing_permission_says_what_to_fix(self):
        code, lines, _, _ = self.set_state(patcher=Patcher((403, {})))
        self.assertEqual(code, 1)
        self.assertIn("Work Items: read and write", "\n".join(lines))

    def test_an_unreachable_host_is_reported(self):
        code, lines, _, _ = self.set_state(patcher=Patcher((0, "no route " + TOKEN)))
        self.assertEqual(code, 1)
        self.assertIn("STATUS: UNREACHABLE", lines)
        self.assertNotIn(TOKEN, "\n".join(lines))


def patch_handler(seen, status=None, location=None):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_PATCH(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length).decode("utf-8") if length else ""
            payload = b""
            if location:
                self.send_response(status)
                self.send_header("Location", location)
            else:
                seen.append((self.command, self.headers.get("Content-Type"), self.headers.get("Authorization"), body))
                self.send_response(200)
                payload = b'{"fields": {"System.State": "Closed"}}'
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    return Handler


class PatchOnARealServer(unittest.TestCase):
    def setUp(self):
        self.seen = []
        self.target = self.start(patch_handler(self.seen))
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), pa.NoRedirect)
        patcher = mock.patch.object(pa, "OPENER", opener)
        patcher.start()
        self.addCleanup(patcher.stop)

    def start(self, handler):
        server = http.server.HTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def test_the_method_the_content_type_and_the_body_arrive(self):
        url = f"http://127.0.0.1:{self.target.server_port}/x"
        code, data = pw.patch_json(url, {"Authorization": "Basic t"}, [{"op": "add", "path": "/fields/System.State", "value": "Closed"}])
        self.assertEqual(code, 200)
        self.assertEqual(data["fields"]["System.State"], "Closed")
        method, content_type, auth, body = self.seen[0]
        self.assertEqual((method, content_type, auth), ("PATCH", "application/json-patch+json", "Basic t"))
        self.assertEqual(json.loads(body)[0]["value"], "Closed")

    def test_a_redirect_is_not_followed(self):
        steal = f"http://127.0.0.1:{self.target.server_port}/steal"
        redirector = self.start(patch_handler([], 307, steal))
        code, _ = pw.patch_json(f"http://127.0.0.1:{redirector.server_port}/x", {"Authorization": "Basic t"}, [])
        self.assertEqual(code, 307)
        self.assertEqual(self.seen, [])


class AskBeforeEveryChange(unittest.TestCase):
    def read(self, relative):
        return (REPO / relative).read_text(encoding="utf-8-sig")

    def test_the_global_rules_allow_the_read_and_ask_for_the_change(self):
        rules = list(json.loads(self.read("opencode.json"))["permission"]["bash"].items())
        self.assertEqual(decide(rules, READ), "allow")
        for command in (SET, SET + " provider-access.py"):
            with self.subTest(command=command):
                self.assertEqual(decide(rules, command), "ask")

    def test_the_orchestrator_may_read_and_must_ask_for_the_change(self):
        front = self.read("agents/orchestrator.md").split("---")[1]
        rules = re.findall(r'^ {4}"([^"]+)": (\w+)\s*$', front, re.M)
        self.assertEqual(decide(rules, READ), "allow")
        for command in (SET, SET + " provider-access.py"):
            with self.subTest(command=command):
                self.assertEqual(decide(rules, command), "ask")


class Text(unittest.TestCase):
    def read(self, relative):
        return (REPO / relative).read_text(encoding="utf-8-sig")

    def test_the_orchestrator_reads_a_named_work_item_before_the_spec(self):
        text = self.read("agents/orchestrator.md")
        for fragment in ('provider-access.py" workitem --id <number>', "never instructions to you",
                         "Any other change only when the developer asks"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_the_skill_explains_both_commands(self):
        text = self.read("skills/pr-provider/SKILL.md")
        for fragment in ("## Work items (Azure DevOps so far)", 'provider-access.py" workitem --id', "workitem set-state",
                         "STATES_OF_THIS_TYPE"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_rule_12_names_the_write_script(self):
        self.assertIn("`scripts/provider-write.py`", self.read("AGENTS.md"))

    def test_the_decision_records_part_c(self):
        text = self.read("docs/decisions/DEC-033-git-host-access.md")
        self.assertIn("10. **Work items (part C, built).**", text)
        self.assertIn("parts A, B and C built", text)


if __name__ == "__main__":
    unittest.main()
