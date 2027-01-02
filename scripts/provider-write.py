#!/usr/bin/env python3
"""provider-write.py - write on the git host of a repository: comment on a pull request (DEC-033, part B).

Usage:
  python provider-write.py comment --pr <number or pull request URL> --text-file FILE [--dry-run] [--repo PATH] [--remote origin]
  python provider-write.py workitem set-state --id N --state NAME [--dry-run] [--repo PATH] [--remote origin]
  python provider-write.py workitem set-state --id N --phase started|review  (forward only, never closes)
set-state reads the work item's type, accepts only a state that the type lists (case does not matter) and changes
System.State with one JSON Patch. --dry-run still reads, so it needs the token, but it sends nothing. A server that
refuses the change (a blocked transition, a missing field, no permission) is reported with its own message.

Every write on a git host is in this script and not in provider-access.py, on purpose: the permission rules allow
provider-access.py without a prompt but never this script, so OpenCode asks the developer before each write, and the
prompt shows the command. The comment text comes from a file, so nothing is put into a shell command.

--pr is a number (the pull request of this repository's remote) or the https URL of a pull request
(.../_git/<repo>/pullrequest/<number>). A URL must have the remote's host or a known git host (the host check of
provider-access.py), otherwise it is refused before any token is read. Azure DevOps only so far.

The token is read from ADO_PAT or AZURE_DEVOPS_EXT_PAT and never printed. No redirect is followed. The comment is
plain (no thread status), so it cannot block a comment-resolution policy. --dry-run prints the endpoint and the text
and makes no call, and needs no token.

Output, one "KEY: value" per line:
  STATUS: OK | DRY_RUN | NO_TOKEN | TOKEN_REJECTED | UNREACHABLE | REFUSED_HOST | UNKNOWN_PROVIDER | REJECTED | ERROR
  PROVIDER, HOST, PR, THREAD, COMMENT_CHARS, PR_URL, REASON (what applies)
Exit code: 0 OK or DRY_RUN, 1 a token problem, an unreachable host or a refused write, 2 refused input or an error.
"""

import argparse
import importlib.util
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from execution.verification import settings  # noqa: E402

ACCESS = Path(__file__).resolve().parent / "provider-access.py"
MAX_TEXT = 10000
PR_PATH = re.compile(r"^(.*)/pullrequest/(\d+)/?$")
HINTS = {
    401: "the token is not accepted",
    403: "the token has no permission to comment; it needs Code: read and write",
    404: "the pull request or repository was not found",
}
ITEM_HINTS = {
    400: "the server's process rules do not allow this change (a transition may be blocked or another field required)",
    401: "the token is not accepted",
    403: "the token has no permission to change work items; it needs Work Items: read and write",
    404: "the work item was not found",
}
EXIT = {"OK": 0, "DRY_RUN": 0, "REJECTED": 1, "UNREACHABLE": 1, "REFUSED_STATE": 2, "ERROR": 2}


def load_access():
    spec = importlib.util.spec_from_file_location("provider_access", ACCESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pa = load_access()


class WriteError(Exception):
    """The write ends with this status."""

    def __init__(self, status, reason, provider="unknown", host=""):
        super().__init__(reason)
        self.status, self.reason, self.provider, self.host = status, reason, provider, host


def load_text(path):
    try:
        text = Path(path).read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeDecodeError) as error:
        raise WriteError("ERROR", f"the text file cannot be read: {error}")
    if not text:
        raise WriteError("ERROR", "the text file is empty")
    if len(text) > MAX_TEXT:
        raise WriteError("ERROR", f"the comment has {len(text)} characters; the limit is {MAX_TEXT}")
    return text


def split_pr(value):
    """(pull request number, https URL of its repository or None for the remote's repository)."""
    value = value.strip()
    if value.isascii() and value.isdigit():
        number, repo_url = int(value), None
    else:
        parts = urllib.parse.urlsplit(value)
        match = PR_PATH.match(parts.path)
        if parts.scheme != "https" or not match:
            raise WriteError(
                "ERROR", "--pr must be a pull request number or an https pull request URL ending in /pullrequest/<number>")
        number, repo_url = int(match.group(2)), f"{parts.scheme}://{parts.netloc}{match.group(1)}"
    if number < 1:
        raise WriteError("ERROR", "the pull request number must be 1 or more")
    return number, repo_url


def send_json(method, url, headers, payload, content_type="application/json"):
    """(status code, parsed JSON or text). Code 0 means the host could not be reached. Never raises."""
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers={**headers, "Content-Type": content_type},
        method=method)
    try:
        with pa.OPENER.open(request, timeout=pa.TIMEOUT) as response:
            raw, code = response.read().decode("utf-8", errors="replace"), response.status
    except urllib.error.HTTPError as error:
        raw, code = pa.error_body(error), error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return 0, str(error)
    try:
        return code, json.loads(raw)
    except ValueError:
        return code, raw


def post_json(url, headers, payload):
    return send_json("POST", url, headers, payload)


def patch_json(url, headers, payload):
    return send_json("PATCH", url, headers, payload, "application/json-patch+json")


def hide(text, token):
    return text.replace(token, "***") if token else text


def refusal_text(code, data, hints=HINTS):
    if 300 <= code < 400:
        hint = "the server answered with a redirect, which is not followed, so the token never goes to another host"
    else:
        hint = hints.get(code, "see the server message")
    text = f"the server did not accept the comment (HTTP {code}): {hint}"
    message = data.get("message") if isinstance(data, dict) else None
    if isinstance(message, str) and message.strip():
        text += "; server message: " + " ".join(message.split())[:200]
    return text


def thread_id(code, data, host, token):
    if code == 0:
        raise WriteError("UNREACHABLE", hide(f"{host} could not be reached: {data}", token), "ado", host)
    if code in (200, 201) and isinstance(data, dict) and data.get("id") is not None:
        return data["id"]
    raise WriteError("REJECTED", hide(refusal_text(code, data), token), "ado", host)


def comment_payload(text):
    return {"comments": [{"parentCommentId": 0, "content": text, "commentType": 1}]}


def post_comment(ctx, text):
    headers = pa.ado_headers(ctx.token)
    pinned = pa.git_value(ctx.module, ctx.args.repo, "config", "--get", "ai-framework.adoApiVersion")
    version, code, data = pa.find_version(ctx.module, ctx.root, headers, pinned)
    pa.judge(ctx.module, code, data, ctx.target, ctx.var, ctx.token)
    code, data = post_json(f"{ctx.endpoint}?api-version={version}", headers, comment_payload(text))
    return thread_id(code, data, ctx.target["host"], ctx.token)


def dry_run_lines(host, pr_id, endpoint, text):
    head = ["STATUS: DRY_RUN", "PROVIDER: ado", f"HOST: {host}", f"PR: {pr_id}", f"ENDPOINT: {endpoint}",
            f"COMMENT_CHARS: {len(text)}", "NOTE: nothing was sent", "COMMENT:"]
    return head + ["  " + line for line in text.splitlines()]


def run_comment(args, env):
    text = load_text(args.text_file)
    pr_id, repo_url = split_pr(args.pr)
    module = pa.load_provider_module()
    target = pa.pick_target(module, args.repo, repo_url, args.remote)
    host = target["host"]
    if target["provider"] != "ado":
        raise WriteError("ERROR", "comments are built for Azure DevOps only so far", target["provider"], host)
    root, project, repo = pa.ado_context(module, target)
    endpoint = (f"{root}/{pa.quote_part(project)}/_apis/git/repositories/{pa.quote_part(repo)}"
                f"/pullrequests/{pr_id}/threads")
    if args.dry_run:
        return dry_run_lines(host, pr_id, endpoint, text)
    var, token = pa.read_token("ado", env)
    if not token:
        raise pa.AccessError("NO_TOKEN", f"${var} is not set in the environment", "ado", host, var)
    if token in text:
        raise WriteError("ERROR", "the comment text contains the token; nothing was sent", "ado", host)
    ctx = SimpleNamespace(module=module, args=args, target=target, endpoint=endpoint, root=root, var=var, token=token)
    thread = post_comment(ctx, text)
    pr_url = f"{root}/{pa.quote_part(project)}/_git/{pa.quote_part(repo)}/pullrequest/{pr_id}"
    return ["STATUS: OK", "PROVIDER: ado", f"HOST: {host}", f"PR: {pr_id}", f"THREAD: {thread}",
            f"COMMENT_CHARS: {len(text)}", f"PR_URL: {pr_url}"]


def short(text, limit=60):
    return " ".join(str(text).split())[:limit]


def find_state(states, wanted):
    """The exact name that the type uses for the wanted state (case does not matter), or None."""
    for name in states:
        if name.casefold() == wanted.strip().casefold():
            return name
    return None


def state_categories(session, type_name):
    """{state name: category} of a work item type, in the order the server lists them."""
    url = f"{pa.quote_part(session.project)}/_apis/wit/workitemtypes/{pa.quote_part(type_name)}"
    _, data = session.get(url)
    states = data.get("states") if isinstance(data, dict) else None
    return {s["name"]: s.get("category") for s in states or [] if isinstance(s, dict) and "name" in s}


def started_state(categories, current):
    if categories.get(current) != "Proposed":
        return current
    return next((n for n, c in categories.items() if c == "InProgress"), current)


def review_state(categories, current):
    if categories.get(current) not in ("Proposed", "InProgress"):
        return current
    named = [n for n, c in categories.items() if c in ("InProgress", "Resolved") and "review" in n.casefold()]
    resolved = [n for n, c in categories.items() if c == "Resolved"]
    return (named + resolved + [current])[0]


def phase_state(categories, current, phase):
    """The state for a phase of the work. It only moves forward, and never to a closed or removed state."""
    pick = started_state if phase == "started" else review_state
    return pick(categories, current)


def state_patch(name):
    return [{"op": "add", "path": "/fields/System.State", "value": name}]


def read_item(session, item_id):
    """(type, current state, the states of the type) of a work item; raises WriteError when it cannot be read."""
    host = session.target["host"]
    code, item, _parent = pa.read_work_item(session.get, session.project, item_id)
    if item is None:
        raise WriteError("ERROR", f"work item {item_id} could not be read (HTTP {code}); nothing was changed", "ado", host)
    fields = item["fields"]
    type_name = str(fields.get("System.WorkItemType", ""))
    _, states = pa.type_states(session.get, session.project, type_name)
    if not states:
        raise WriteError("ERROR", f"the states of the type {type_name} could not be read; nothing was changed", "ado", host)
    return type_name, str(fields.get("System.State", "")), states


def choose_state(type_name, states, wanted, host):
    name = find_state(states, wanted)
    if name is None:
        raise WriteError(
            "REFUSED_STATE",
            f"'{short(wanted)}' is not a state of {type_name}; its states are: {', '.join(states)}", "ado", host)
    return name


def new_state(code, data, host, token):
    if code == 0:
        raise WriteError("UNREACHABLE", hide(f"{host} could not be reached: {data}", token), "ado", host)
    fields = data.get("fields") if isinstance(data, dict) else None
    if code in (200, 201) and isinstance(fields, dict) and "System.State" in fields:
        return str(fields["System.State"])
    raise WriteError("REJECTED", hide(refusal_text(code, data, ITEM_HINTS), token), "ado", host)


def auto_state_on(repo):
    """workItem.autoState, true unless a level sets it to false (DEC-066)."""
    try:
        block = settings.load(repo or ".")[0].get("workItem", {})
    except settings.SettingsError as error:
        raise WriteError("ERROR", str(error), "ado") from None
    return not (isinstance(block, dict) and block.get("autoState") is False)


def run_set_state(args, env):
    if args.phase and not auto_state_on(args.repo):
        return ["STATUS: UNCHANGED", "NOTE: workItem.autoState is off; nothing was sent"]
    module = pa.load_provider_module()
    session = pa.open_ado_session(module, args.repo, None, args.remote, env)
    host = session.target["host"]
    if args.state and session.token in args.state:
        raise WriteError("ERROR", "the state text contains the token; nothing was sent", "ado", host)
    type_name, current, states = read_item(session, args.id)
    if args.phase:
        name = phase_state(state_categories(session, type_name), current, args.phase)
    else:
        name = choose_state(type_name, states, args.state, host)
    head = ["PROVIDER: ado", f"HOST: {host}", f"WORK_ITEM: {args.id}", f"TYPE: {type_name}", f"STATE_BEFORE: {current}"]
    if name == current:
        return ["STATUS: UNCHANGED"] + head + ["NOTE: there is nothing to change; nothing was sent"]
    url = f"{session.root}/{pa.quote_part(session.project)}/_apis/wit/workitems/{args.id}?api-version={session.version}"
    if args.dry_run:
        return ["STATUS: DRY_RUN"] + head + [f"NEW_STATE: {name}", f"ENDPOINT: {url.split('?')[0]}", "NOTE: nothing was sent"]
    code, data = patch_json(url, session.headers, state_patch(name))
    return ["STATUS: OK"] + head + [f"STATE_AFTER: {new_state(code, data, host, session.token)}"]


def run(args, env):
    if args.command == "workitem":
        return run_set_state(args, env)
    return run_comment(args, env)


def emit_error(error):
    print(f"STATUS: {error.status}")
    print(f"PROVIDER: {error.provider}")
    if error.host:
        print(f"HOST: {error.host}")
    print(f"REASON: {error.reason}")


def parse(argv):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", default=".")
    common.add_argument("--remote", default="origin")
    common.add_argument("--dry-run", action="store_true")
    parser = argparse.ArgumentParser(description="Write on the git host of a repository: comment on a pull request, "
                                                 "change the state of a work item.")
    commands = parser.add_subparsers(dest="command", required=True)
    comment = commands.add_parser("comment", parents=[common])
    comment.add_argument("--pr", required=True)
    comment.add_argument("--text-file", required=True)
    item = commands.add_parser("workitem", parents=[common])
    item.add_argument("action", choices=["set-state"])
    item.add_argument("--id", type=int, required=True)
    target = item.add_mutually_exclusive_group(required=True)
    target.add_argument("--state")
    target.add_argument("--phase", choices=["started", "review"])
    return parser.parse_args(argv)


def main(argv=None, env=None):
    args = parse(argv)
    env = os.environ if env is None else env
    try:
        lines = run(args, env)
    except pa.AccessError as error:
        pa.emit(error.status, error.provider, error.host, error.variable, error.reason)
        return pa.EXIT[error.status]
    except WriteError as error:
        emit_error(error)
        return EXIT[error.status]
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
