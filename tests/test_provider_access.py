import base64
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tests"))
from test_shell_permissions import decide  # noqa: E402

SCRIPT = REPO / "scripts" / "provider-access.py"
SPEC = importlib.util.spec_from_file_location("provider_access", SCRIPT)
pa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pa)
TOKEN = "tok-SECRET-123"
GITHUB = "https://github.com/o/r.git"
ADO = "https://org@dev.azure.com/org/proj/_git/repo"


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def fields(text):
    return dict(line.split(": ", 1) for line in text.splitlines() if ": " in line)


class Fake:
    """Stands in for get_json: records the calls and answers in order (the last answer repeats)."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, url, headers):
        self.calls.append((url, dict(headers)))
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


class CheckCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        git(self.repo, "init", "-q", "--template=", "-b", "main")

    def remote(self, url):
        git(self.repo, "remote", "add", "origin", url)

    def run_check(self, env, answers=((200, {}),), extra=()):
        fake = Fake(*answers)
        out = StringIO()
        with mock.patch.object(pa, "get_json", fake), redirect_stdout(out):
            code = pa.main(["check", "--repo", str(self.repo), *extra], env)
        return code, out.getvalue(), fake


class Providers(CheckCase):
    def test_github_with_a_valid_token(self):
        self.remote(GITHUB)
        code, out, fake = self.run_check({"GITHUB_TOKEN": TOKEN}, ((200, {"login": "me"}),))
        self.assertEqual(code, 0, out)
        self.assertEqual(fields(out)["STATUS"], "OK")
        self.assertEqual(fields(out)["VARIABLE"], "GITHUB_TOKEN")
        self.assertEqual(fake.calls[0][0], "https://api.github.com/user")
        self.assertEqual(fake.calls[0][1]["Authorization"], f"Bearer {TOKEN}")
        self.assertNotIn(TOKEN, out)

    def test_gh_token_is_accepted_too(self):
        self.remote(GITHUB)
        code, out, _ = self.run_check({"GH_TOKEN": TOKEN})
        self.assertEqual(code, 0)
        self.assertEqual(fields(out)["VARIABLE"], "GH_TOKEN")

    def test_gitlab_uses_the_private_token_header(self):
        self.remote("git@gitlab.com:g/p.git")
        code, out, fake = self.run_check({"GITLAB_TOKEN": TOKEN})
        self.assertEqual(code, 0, out)
        self.assertEqual(fake.calls[0][0], "https://gitlab.com/api/v4/user")
        self.assertEqual(fake.calls[0][1]["PRIVATE-TOKEN"], TOKEN)
        self.assertNotIn(TOKEN, out)

    def test_azure_devops_uses_basic_auth_on_the_organization(self):
        self.remote(ADO)
        code, out, fake = self.run_check({"ADO_PAT": TOKEN}, ((200, {"value": []}),))
        self.assertEqual(code, 0, out)
        self.assertEqual(fake.calls[0][0], "https://dev.azure.com/org/_apis/projects?$top=1&api-version=7.1")
        expected = "Basic " + base64.b64encode(f":{TOKEN}".encode()).decode()
        self.assertEqual(fake.calls[0][1]["Authorization"], expected)
        self.assertNotIn(TOKEN, out)

    def test_azure_devops_walks_down_the_api_versions_only_on_a_version_error(self):
        self.remote(ADO)
        rejected = (400, {"message": "The requested version is not supported"})
        code, out, fake = self.run_check({"AZURE_DEVOPS_EXT_PAT": TOKEN}, (rejected, (200, {"value": []})))
        self.assertEqual(code, 0, out)
        self.assertIn("api-version=7.1", fake.calls[0][0])
        self.assertIn("api-version=7.0", fake.calls[1][0])

    def test_azure_devops_sign_in_page_is_a_rejected_token(self):
        self.remote(ADO)
        code, out, _ = self.run_check({"ADO_PAT": TOKEN}, ((203, "<html>sign in</html>"),))
        self.assertEqual(code, 1)
        self.assertEqual(fields(out)["STATUS"], "TOKEN_REJECTED")


class TokenProblems(CheckCase):
    def test_a_missing_token_says_which_variable_and_how(self):
        self.remote(GITHUB)
        code, out, fake = self.run_check({})
        self.assertEqual(code, 1)
        result = fields(out)
        self.assertEqual(result["STATUS"], "NO_TOKEN")
        self.assertEqual(result["VARIABLE"], "GITHUB_TOKEN")
        self.assertIn("SetEnvironmentVariable('GITHUB_TOKEN'", result["HOW"])
        self.assertIn("not in the chat", result["HOW"])
        self.assertEqual(fake.calls, [])

    def test_a_rejected_token_is_never_printed(self):
        self.remote(GITHUB)
        code, out, _ = self.run_check({"GITHUB_TOKEN": TOKEN}, ((401, {"message": "Bad credentials " + TOKEN}),))
        self.assertEqual(code, 1)
        self.assertEqual(fields(out)["STATUS"], "TOKEN_REJECTED")
        self.assertNotIn(TOKEN, out)
        self.assertNotIn("Bad credentials", out)

    def test_an_unreachable_host_is_reported_without_the_token(self):
        self.remote(GITHUB)
        code, out, _ = self.run_check({"GITHUB_TOKEN": TOKEN}, ((0, "no route " + TOKEN),))
        self.assertEqual(code, 1)
        self.assertEqual(fields(out)["STATUS"], "UNREACHABLE")
        self.assertNotIn(TOKEN, out)

    def test_a_redirect_is_not_followed_and_reported(self):
        self.remote(GITHUB)
        code, out, _ = self.run_check({"GITHUB_TOKEN": TOKEN}, ((302, ""),))
        self.assertEqual(code, 1)
        self.assertIn("redirect", fields(out)["REASON"])

    def test_the_opener_refuses_redirects(self):
        self.assertIsNone(pa.NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://evil.example/"))


class UrlFromThePrompt(CheckCase):
    def test_an_unknown_host_is_refused_and_no_token_is_used(self):
        self.remote(GITHUB)
        for url in ("https://evil.example/x", "http://github.com/x", "https://github.com:8443/x",
                    "https://x.visualstudio.com.evil.com/a"):
            with self.subTest(url=url):
                code, out, fake = self.run_check({"GITHUB_TOKEN": TOKEN}, extra=("--url", url))
                self.assertEqual(code, 2)
                self.assertEqual(fields(out)["STATUS"], "REFUSED_HOST")
                self.assertEqual(fake.calls, [])

    def test_a_known_host_may_differ_from_the_remote(self):
        self.remote(ADO)
        code, out, fake = self.run_check({"GITHUB_TOKEN": TOKEN}, extra=("--url", "https://github.com/o/r/issues/1"))
        self.assertEqual(code, 0, out)
        self.assertEqual(fields(out)["PROVIDER"], "github")
        self.assertEqual(fake.calls[0][0], "https://api.github.com/user")

    def test_an_azure_devops_work_item_url_gives_the_organization(self):
        self.remote(GITHUB)
        url = "https://dev.azure.com/contoso/proj/_workitems/edit/5"
        code, out, fake = self.run_check({"ADO_PAT": TOKEN}, ((200, {"value": []}),), extra=("--url", url))
        self.assertEqual(code, 0, out)
        self.assertTrue(fake.calls[0][0].startswith("https://dev.azure.com/contoso/_apis/projects"))

    def test_the_host_of_the_remote_is_allowed_for_a_self_hosted_server(self):
        self.remote("https://git.corp.example/g/p.git")
        git(self.repo, "config", "ai-framework.provider", "gitlab")
        code, out, fake = self.run_check({"GITLAB_TOKEN": TOKEN}, extra=("--url", "https://git.corp.example/g/p/-/issues/3"))
        self.assertEqual(code, 0, out)
        self.assertEqual(fake.calls[0][0], "https://git.corp.example/api/v4/user")


class WhenThereIsNothingToCheck(CheckCase):
    def test_no_remote_and_no_url_is_an_error(self):
        code, out, fake = self.run_check({"GITHUB_TOKEN": TOKEN})
        self.assertEqual(code, 2)
        self.assertEqual(fields(out)["STATUS"], "ERROR")
        self.assertEqual(fake.calls, [])

    def test_an_unknown_provider_says_how_to_set_it(self):
        self.remote("https://git.corp.example/g/p.git")
        code, out, _ = self.run_check({"GITHUB_TOKEN": TOKEN})
        self.assertEqual(code, 2)
        self.assertEqual(fields(out)["STATUS"], "UNKNOWN_PROVIDER")
        self.assertIn("ai-framework.provider", fields(out)["REASON"])


class AdoRoot(unittest.TestCase):
    def target(self, host, path, netloc=None):
        return {"host": host, "path": path, "scheme": "https", "netloc": netloc or host, "provider": "ado"}

    def test_the_roots(self):
        module = pa.load_provider_module()
        cases = [
            (self.target("dev.azure.com", "org/proj/_git/repo"), "https://dev.azure.com/org"),
            (self.target("dev.azure.com", "org/proj/_workitems/edit/5"), "https://dev.azure.com/org"),
            (self.target("contoso.visualstudio.com", "proj/_workitems/edit/5"), "https://contoso.visualstudio.com"),
        ]
        for target, expected in cases:
            with self.subTest(host=target["host"], path=target["path"]):
                self.assertEqual(pa.ado_root(module, target), expected)

    def test_an_on_premises_server_keeps_its_collection(self):
        module = pa.load_provider_module()
        target = self.target("tfs.corp", "tfs/DefaultCollection/Proj/_git/Repo", "tfs.corp:8080")
        self.assertIn("DefaultCollection", pa.ado_root(module, target))

    def test_an_url_without_an_organization_is_an_error(self):
        module = pa.load_provider_module()
        with self.assertRaises(pa.AccessError):
            pa.ado_root(module, self.target("tfs.corp", "somewhere"))


class NoWritesAndText(unittest.TestCase):
    def read(self, relative):
        return (REPO / relative).read_text(encoding="utf-8-sig")

    def test_the_script_has_no_write_call(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for method in ('"POST"', '"PUT"', '"PATCH"', '"DELETE"', "method=\"POST\""):
            with self.subTest(method=method):
                self.assertNotIn(method, text)

    def test_the_default_agent_may_run_the_script(self):
        bash = json.loads(self.read("opencode.json"))["permission"]["bash"]
        for exe in ("python", "python3"):
            command = f"{exe} scripts/provider-access.py check"
            with self.subTest(command=command):
                self.assertEqual(decide(bash, command), "allow")

    def test_first_run_checks_the_git_host_and_never_asks_for_a_token(self):
        text = self.read("skills/first-run-analysis/SKILL.md")
        for fragment in ("## Step 3e", 'scripts/provider-access.py" check', "Never ask the developer to paste a token",
                         "Git host access:"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, text)

    def test_rule_12_allows_only_the_provider_scripts(self):
        text = self.read("AGENTS.md")
        self.assertIn("framework's own\nprovider scripts", text)
        self.assertIn("An agent never makes\nsuch a call itself.", text)


if __name__ == "__main__":
    unittest.main()
