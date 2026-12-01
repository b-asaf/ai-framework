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
TOKEN = "tok-SECRET-123"
ADO = "https://org@dev.azure.com/org/proj/_git/repo"
THREADS = "https://dev.azure.com/org/proj/_apis/git/repositories/repo/pullrequests/7/threads?api-version=7.1"
WRITE = 'python "$HOME/.config/opencode/scripts/provider-write.py" comment --pr 7 --text-file .ai-framework/comment.txt'
BYPASS = WRITE + " provider-access.py"
CHECK = 'python "$HOME/.config/opencode/scripts/provider-access.py" check'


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


class Net:
    """Stands in for the network: records the calls and answers."""

    def __init__(self, post_answer=(200, {"id": 33}), get_answer=(200, {"value": []})):
        self.gets, self.posts = [], []
        self.post_answer, self.get_answer = post_answer, get_answer

    def get(self, url, headers):
        self.gets.append(url)
        return self.get_answer

    def post(self, url, headers, payload):
        self.posts.append((url, dict(headers), payload))
        return self.post_answer


class WriteCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "--template=", "-b", "main")
        git(self.repo, "remote", "add", "origin", ADO)

    def comment(self, text="Looks good", pr="7", env=None, extra=(), net=None):
        net = net or Net()
        path = self.tmp / "c.txt"
        if text is not None:
            path.write_text(text, encoding="utf-8", newline="\n")
        env = {"ADO_PAT": TOKEN} if env is None else env
        out = StringIO()
        with mock.patch.object(pw.pa, "get_json", net.get), mock.patch.object(pw, "post_json", net.post), \
                redirect_stdout(out):
            code = pw.main(["comment", "--repo", str(self.repo), "--pr", pr, "--text-file", str(path), *extra], env)
        return code, out.getvalue().splitlines(), net


class Posting(WriteCase):
    def test_a_comment_is_posted_to_the_threads_of_the_pull_request(self):
        code, lines, net = self.comment()
        self.assertEqual(code, 0, lines)
        for expected in ("STATUS: OK", "THREAD: 33", "PR: 7", "COMMENT_CHARS: 10",
                         "PR_URL: https://dev.azure.com/org/proj/_git/repo/pullrequest/7"):
            with self.subTest(line=expected):
                self.assertIn(expected, lines)
        url, headers, payload = net.posts[0]
        self.assertEqual(url, THREADS)
        self.assertEqual(payload, {"comments": [{"parentCommentId": 0, "content": "Looks good", "commentType": 1}]})
        self.assertTrue(headers["Authorization"].startswith("Basic "))
        self.assertNotIn(TOKEN, "\n".join(lines))

    def test_a_pull_request_url_names_its_own_repository(self):
        code, lines, net = self.comment(pr="https://dev.azure.com/org/proj/_git/other/pullrequest/9")
        self.assertEqual(code, 0, lines)
        self.assertIn("/repositories/other/pullrequests/9/threads", net.posts[0][0])

    def test_the_token_is_checked_before_anything_is_posted(self):
        code, lines, net = self.comment(net=Net(get_answer=(401, {})))
        self.assertEqual(code, 1)
        self.assertIn("STATUS: TOKEN_REJECTED", lines)
        self.assertEqual(net.posts, [])


class DryRun(WriteCase):
    def test_dry_run_shows_the_text_and_calls_nothing_and_needs_no_token(self):
        code, lines, net = self.comment(text="Line one\nLine two", env={}, extra=("--dry-run",))
        self.assertEqual(code, 0, lines)
        for expected in ("STATUS: DRY_RUN", "NOTE: nothing was sent", "COMMENT:", "  Line one", "  Line two"):
            with self.subTest(line=expected):
                self.assertIn(expected, lines)
        self.assertIn(f"ENDPOINT: {THREADS.split('?')[0]}", lines)
        self.assertEqual((net.gets, net.posts), ([], []))


class Refusals(WriteCase):
    def test_a_missing_token_says_which_variable_and_sends_nothing(self):
        code, lines, net = self.comment(env={})
        self.assertEqual(code, 1)
        self.assertIn("STATUS: NO_TOKEN", lines)
        self.assertIn("VARIABLE: ADO_PAT", lines)
        self.assertEqual((net.gets, net.posts), ([], []))

    def test_an_unknown_host_is_refused_and_nothing_is_called(self):
        code, lines, net = self.comment(pr="https://evil.example/o/p/_git/r/pullrequest/1")
        self.assertEqual(code, 2)
        self.assertIn("STATUS: REFUSED_HOST", lines)
        self.assertEqual((net.gets, net.posts), ([], []))

    def test_bad_pull_request_values_are_errors(self):
        for value in ("abc", "0", "-3", "7x", "http://dev.azure.com/org/proj/_git/r/pullrequest/1",
                      "https://dev.azure.com/org/proj/_git/r"):
            with self.subTest(value=value):
                code, lines, net = self.comment(pr=value)
                self.assertEqual(code, 2)
                self.assertIn("STATUS: ERROR", lines)
                self.assertEqual((net.gets, net.posts), ([], []))

    def test_a_bad_text_file_is_an_error(self):
        for text in ("", "   \n", "x" * 10001, None):
            with self.subTest(length=None if text is None else len(text)):
                code, lines, net = self.comment(text=text)
                self.assertEqual(code, 2)
                self.assertIn("STATUS: ERROR", lines)
                self.assertEqual((net.gets, net.posts), ([], []))

    def test_a_text_that_contains_the_token_is_refused(self):
        code, lines, net = self.comment(text=f"my token is {TOKEN}")
        self.assertEqual(code, 2)
        self.assertEqual(net.posts, [])
        self.assertNotIn(TOKEN, "\n".join(lines))

    def test_other_providers_are_not_built_yet(self):
        git(self.repo, "remote", "set-url", "origin", "https://github.com/o/r.git")
        code, lines, net = self.comment(env={"GITHUB_TOKEN": TOKEN})
        self.assertEqual(code, 2)
        self.assertTrue(any("Azure DevOps only" in line for line in lines))
        self.assertEqual((net.gets, net.posts), ([], []))


class WhenTheServerSaysNo(WriteCase):
    def test_a_missing_write_permission_says_what_to_fix_and_hides_the_token(self):
        net = Net(post_answer=(403, {"message": "No permission for " + TOKEN}))
        code, lines, _ = self.comment(net=net)
        text = "\n".join(lines)
        self.assertEqual(code, 1)
        self.assertIn("STATUS: REJECTED", lines)
        self.assertIn("Code: read and write", text)
        self.assertNotIn(TOKEN, text)

    def test_not_found_and_other_codes_are_rejected(self):
        for code_in, hint in ((404, "not found"), (500, "HTTP 500")):
            with self.subTest(code=code_in):
                code, lines, _ = self.comment(net=Net(post_answer=(code_in, {})))
                self.assertEqual(code, 1)
                self.assertIn(hint, "\n".join(lines))

    def test_an_answer_without_a_thread_id_is_rejected(self):
        code, lines, _ = self.comment(net=Net(post_answer=(200, {})))
        self.assertEqual(code, 1)
        self.assertIn("STATUS: REJECTED", lines)

    def test_a_redirect_answer_is_reported(self):
        code, lines, _ = self.comment(net=Net(post_answer=(302, "")))
        self.assertEqual(code, 1)
        self.assertIn("redirect", "\n".join(lines))

    def test_an_unreachable_host_is_reported_without_the_token(self):
        code, lines, _ = self.comment(net=Net(post_answer=(0, "no route " + TOKEN)))
        self.assertEqual(code, 1)
        self.assertIn("STATUS: UNREACHABLE", lines)
        self.assertNotIn(TOKEN, "\n".join(lines))


def make_handler(seen, status=None, location=None):
    class Handler(http.server.BaseHTTPRequestHandler):
        def handle_any(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            if location:
                self.send_response(status)
                self.send_header("Location", location)
            else:
                seen.append(self.headers.get("Authorization"))
                self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_GET = handle_any
        do_POST = handle_any

        def log_message(self, *args):
            pass

    return Handler


class NoRedirectOnARealServer(unittest.TestCase):
    """A redirect must never carry the token to a second host, for a read and for a write."""

    def setUp(self):
        self.seen = []
        self.target = self.start(make_handler(self.seen))
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), pw.pa.NoRedirect)
        patcher = mock.patch.object(pw.pa, "OPENER", opener)
        patcher.start()
        self.addCleanup(patcher.stop)

    def start(self, handler):
        server = http.server.HTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def redirector(self, status):
        steal = f"http://127.0.0.1:{self.target.server_port}/steal"
        return self.start(make_handler([], status, steal))

    def test_the_real_opener_has_the_no_redirect_handler(self):
        real = urllib.request.build_opener(pw.pa.NoRedirect)
        self.assertTrue(any(isinstance(h, pw.pa.NoRedirect) for h in real.handlers))
        self.assertIsNone(pw.pa.NoRedirect().redirect_request(None, None, 302, "Found", {}, "http://x/"))

    def test_a_read_is_not_redirected(self):
        server = self.redirector(302)
        code, _ = pw.pa.get_json(f"http://127.0.0.1:{server.server_port}/x", {"Authorization": "Basic t"})
        self.assertEqual(code, 302)
        self.assertEqual(self.seen, [])

    def test_a_write_is_not_redirected(self):
        server = self.redirector(307)
        code, _ = pw.post_json(f"http://127.0.0.1:{server.server_port}/x", {"Authorization": "Basic t"}, {"a": 1})
        self.assertEqual(code, 307)
        self.assertEqual(self.seen, [])

    def test_a_write_without_a_redirect_reaches_the_server_with_its_header(self):
        code, _ = pw.post_json(f"http://127.0.0.1:{self.target.server_port}/x", {"Authorization": "Basic t"}, {"a": 1})
        self.assertEqual(code, 200)
        self.assertEqual(self.seen, ["Basic t"])


class AskBeforeEveryWrite(unittest.TestCase):
    """The default agent and the orchestrator are asked before provider-write.py runs; provider-access.py stays allowed."""

    def read(self, relative):
        return (REPO / relative).read_text(encoding="utf-8-sig")

    def test_the_global_rules_ask_even_when_the_command_names_provider_access(self):
        rules = list(json.loads(self.read("opencode.json"))["permission"]["bash"].items())
        for command in (WRITE, BYPASS, WRITE.replace("python ", "python3 ", 1), BYPASS.replace("python ", "python3 ", 1)):
            with self.subTest(command=command):
                self.assertEqual(decide(rules, command), "ask")
        self.assertEqual(decide(rules, CHECK), "allow")

    def test_the_ask_rule_comes_after_the_allow_lines_it_must_override(self):
        order = list(json.loads(self.read("opencode.json"))["permission"]["bash"])
        self.assertGreater(order.index("*provider-write.py*"), order.index("python *scripts*provider-access.py*"))
        self.assertGreater(order.index("*provider-write.py*"), order.index("Get-ChildItem *"))

    def test_the_orchestrator_asks(self):
        front = self.read("agents/orchestrator.md").split("---")[1]
        rules = re.findall(r'^ {4}"([^"]+)": (\w+)\s*$', front, re.M)
        for command in (WRITE, BYPASS):
            with self.subTest(command=command):
                self.assertEqual(decide(rules, command), "ask")

    def test_no_allow_line_names_the_write_script(self):
        self.assertNotIn("allow", [line.split(": ")[-1].strip() for line in
                                   self.read("opencode.json").splitlines() if "provider-write" in line and '"allow"' in line])
        text = (REPO / "scripts" / "provider-access.py").read_text(encoding="utf-8")
        self.assertNotIn('"POST"', text)


class Text(unittest.TestCase):
    def read(self, relative):
        return (REPO / relative).read_text(encoding="utf-8-sig")

    def test_the_skill_says_when_and_how_to_comment(self):
        text = self.read("skills/pr-provider/SKILL.md")
        for fragment in ("## Commenting on another pull request", "Never comment on a pull request on your own initiative",
                         "provider-write.py\" comment", "OpenCode asks the developer before it runs"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_the_decision_records_part_b(self):
        text = self.read("docs/decisions/DEC-033-git-host-access.md")
        self.assertIn("9. **Comments (part B, built).**", text)
        self.assertIn("parts A and B built; part C proposed", text)


if __name__ == "__main__":
    unittest.main()
