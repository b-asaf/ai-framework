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
CLOUD = "https://org@dev.azure.com/org/proj/_git/repo"
SERVER = "https://ado.corp.example/Coll/Proj/_git/repo"
BACKLOG = "https://ado.corp.example/Coll/Proj/_backlogs/backlog/PROJECT-C/Features/?workitem=52624"
TYPE = {"name": "Task", "states": [{"name": "New"}, {"name": "Active"}, {"name": "Closed"}]}


def routes(item_id):
    item = {
        "id": item_id,
        "fields": {"System.WorkItemType": "Task", "System.State": "Active", "System.Title": "Number formatting",
                   "System.Description": "<p>Show 247,2.</p>"},
        "relations": [],
    }
    return [
        (f"/_apis/wit/workitems/{item_id}", (200, item)),
        ("/_apis/wit/workitemtypes/Task", (200, TYPE)),
        ("projects?$top=1", (200, {"value": []})),
    ]


def fields(lines):
    return dict(line.split(": ", 1) for line in lines if ": " in line)


class Router:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, url, headers):
        self.calls.append(url)
        for part, answer in self.answers:
            if part in url:
                return answer
        return 404, {}


class WorkspaceCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def git(self, folder, *args):
        subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)

    def make_repo(self, name, remote=None):
        path = self.folder / name
        path.mkdir()
        self.git(path, "init", "-q", "--template=", "-b", "main")
        if remote:
            self.git(path, "remote", "add", "origin", remote)
        return path

    def run_item(self, answers, extra, env=None, folder=None):
        router, out = Router(answers), StringIO()
        env = {"ADO_PAT": TOKEN} if env is None else env
        with mock.patch.object(pa, "get_json", router), redirect_stdout(out):
            code = pa.main(["workitem", "--repo", str(folder or self.folder), *extra], env)
        return code, out.getvalue().splitlines(), router


class InAWorkspaceFolder(WorkspaceCase):
    def test_the_first_subfolder_with_the_remote_is_used_and_named(self):
        self.make_repo("alpha")
        self.make_repo("beta", CLOUD)
        (self.folder / "docs").mkdir()
        code, lines, _ = self.run_item(routes(52330), ("--id", "52330"))
        self.assertEqual(code, 0, lines)
        self.assertIn("WORK_ITEM: 52330", lines)
        self.assertEqual(Path(fields(lines)["REPO"]).name, "beta")

    def test_the_next_repository_is_tried_when_the_item_is_not_in_the_first(self):
        self.make_repo("beta", CLOUD)
        self.make_repo("gamma", SERVER)
        answers = [("dev.azure.com/org/proj/_apis/wit/workitems/52624", (404, {}))] + routes(52624)
        code, lines, router = self.run_item(answers, ("--id", "52624"))
        self.assertEqual(code, 0, lines)
        self.assertEqual(Path(fields(lines)["REPO"]).name, "gamma")
        self.assertTrue(any(url.startswith("https://ado.corp.example/") for url in router.calls), router.calls)

    def test_a_backlog_link_with_a_query_gives_the_number(self):
        self.make_repo("gamma", SERVER)
        code, lines, _ = self.run_item(routes(52624), ("--url", BACKLOG))
        self.assertEqual(code, 0, lines)
        self.assertIn("WORK_ITEM: 52624", lines)

    def test_a_url_of_a_host_that_no_repository_has_is_refused_and_no_token_is_used(self):
        self.make_repo("beta", CLOUD)
        self.make_repo("gamma", CLOUD)
        code, lines, router = self.run_item(routes(52624), ("--url", BACKLOG))
        self.assertEqual(code, 2)
        self.assertEqual(fields(lines)["STATUS"], "ERROR")
        self.assertIn("beta, gamma", fields(lines)["REASON"])
        self.assertEqual(router.calls, [])

    def test_an_item_that_no_repository_can_read_names_the_repositories_tried(self):
        self.make_repo("beta", CLOUD)
        self.make_repo("gamma", SERVER)
        code, lines, _ = self.run_item([("/_apis/wit/workitems/52624", (404, {}))] + routes(52624)[1:], ("--id", "52624"))
        self.assertEqual(code, 2)
        self.assertIn("could not be read in any repository tried (beta, gamma)", fields(lines)["REASON"])

    def test_a_folder_without_a_repository_is_an_error_and_nothing_is_called(self):
        (self.folder / "docs").mkdir()
        self.make_repo("no-remote")
        code, lines, router = self.run_item(routes(1), ("--id", "1"))
        self.assertEqual(code, 2)
        self.assertEqual(fields(lines)["STATUS"], "ERROR")
        self.assertIn("no repository", fields(lines)["REASON"])
        self.assertEqual(router.calls, [])

    def test_a_missing_token_stops_at_once_and_names_the_variable(self):
        self.make_repo("beta", CLOUD)
        self.make_repo("gamma", SERVER)
        code, lines, router = self.run_item(routes(52624), ("--id", "52624"), env={})
        self.assertEqual(code, 1)
        self.assertEqual(fields(lines)["STATUS"], "NO_TOKEN")
        self.assertEqual(router.calls, [])

    def test_a_folder_that_is_a_repository_prints_no_repo_line(self):
        path = self.make_repo("beta", CLOUD)
        code, lines, _ = self.run_item(routes(52330), ("--id", "52330"), folder=path)
        self.assertEqual(code, 0, lines)
        self.assertFalse([line for line in lines if line.startswith("REPO:")], lines)

    def test_the_token_is_never_printed(self):
        self.make_repo("beta", CLOUD)
        _, lines, _ = self.run_item(routes(52330), ("--id", "52330"))
        self.assertNotIn(TOKEN, "\n".join(lines))


class NumberInUrl(unittest.TestCase):
    def test_both_forms_give_the_number(self):
        for url, number in (
            ("https://h/c/p/_workitems/edit/5", 5),
            ("https://h/c/p/_workitems/edit/5/?fullScreen=true#x", 5),
            ("https://h/c/p/_backlogs/backlog/T/Features/?workitem=25955", 25955),
            ("https://h/c/p/_boards/board/t/T/Stories?workitem=7&showParents=true", 7),
            ("https://h/c/p/_boards/board/t/T/Stories?WorkItem=8", 8),
        ):
            with self.subTest(url=url):
                self.assertEqual(pa.number_in_url(url), number)

    def test_other_urls_give_no_number(self):
        for url in ("https://h/c/p/_git/repo", "https://h/c/p?workitem=abc", "https://h/c/p?workitem=1&workitem=2",
                    "https://h/c/p?workitem=", "https://github.com/o/r/issues/5"):
            with self.subTest(url=url):
                with self.assertRaises(pa.AccessError) as caught:
                    pa.number_in_url(url)
                self.assertEqual(caught.exception.status, "ERROR")
                self.assertIn("not built", caught.exception.reason)


class WorkspaceText(unittest.TestCase):
    def read(self, relative):
        return (REPO / relative).read_text(encoding="utf-8-sig")

    def test_rule_15_names_the_subfolder_search_and_the_default_agent_step(self):
        text = self.read("AGENTS.md")
        rule = text[text.index('<rule id="15" name="named-work-item">'):text.index("</rules>")]
        for fragment in ("`?workitem=<number>`", "looks in the subfolders itself", "prints the `REPO:` it used",
                         "Do not ask the developer for a path or a URL first",
                         "only the developer declares that (Check 2)",
                         "Only the orchestrator carries a work item through the task flow",
                         "tell the developer to switch to the orchestrator agent",
                         "Do not create a branch, edit files or choose a lane yourself"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, rule)

    def test_the_orchestrator_and_the_skill_say_the_same(self):
        for relative in ("agents/orchestrator.md", "skills/pr-provider/SKILL.md"):
            text = self.read(relative)
            for fragment in ("?workitem=", "looks in the subfolders itself", "prints the `REPO:` it used",
                             "only the developer declares that (Check 2)" if relative.startswith("agents")
                             else "AGENTS.md rule 15"):
                with self.subTest(file=relative, fragment=fragment):
                    self.assertIn(fragment, text)

    def test_the_decision_records_the_workspace_search(self):
        text = self.read("docs/decisions/DEC-033-git-host-access.md")
        self.assertIn("12. **Work items in a workspace folder, backlog links, and what the default agent does next (built).**", text)


if __name__ == "__main__":
    unittest.main()
