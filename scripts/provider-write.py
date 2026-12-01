#!/usr/bin/env python3
"""provider-write.py - write on the git host of a repository: comment on a pull request (DEC-033, part B).

Usage:
  python provider-write.py comment --pr <number or pull request URL> --text-file FILE [--dry-run] [--repo PATH] [--remote origin]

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

ACCESS = Path(__file__).resolve().parent / "provider-access.py"
MAX_TEXT = 10000
PR_PATH = re.compile(r"^(.*)/pullrequest/(\d+)/?$")
HINTS = {
    401: "the token is not accepted",
    403: "the token has no permission to comment; it needs Code: read and write",
    404: "the pull request or repository was not found",
}
EXIT = {"OK": 0, "DRY_RUN": 0, "REJECTED": 1, "UNREACHABLE": 1, "ERROR": 2}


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


def post_json(url, headers, payload):
    """(status code, parsed JSON or text). Code 0 means the host could not be reached. Never raises."""
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers={**headers, "Content-Type": "application/json"},
        method="POST")
    try:
        with pa.OPENER.open(request, timeout=pa.TIMEOUT) as response:
            raw, code = response.read().decode("utf-8", errors="replace"), response.status
    except urllib.error.HTTPError as error:
        raw, code = error.read().decode("utf-8", errors="replace"), error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return 0, str(error)
    try:
        return code, json.loads(raw)
    except ValueError:
        return code, raw


def hide(text, token):
    return text.replace(token, "***") if token else text


def refusal_text(code, data):
    if 300 <= code < 400:
        hint = "the server answered with a redirect, which is not followed, so the token never goes to another host"
    else:
        hint = HINTS.get(code, "see the server message")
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


def run(args, env):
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


def emit_error(error):
    print(f"STATUS: {error.status}")
    print(f"PROVIDER: {error.provider}")
    if error.host:
        print(f"HOST: {error.host}")
    print(f"REASON: {error.reason}")


def parse(argv):
    parser = argparse.ArgumentParser(description="Comment on a pull request of the repository's git host.")
    parser.add_argument("command", choices=["comment"])
    parser.add_argument("--pr", required=True)
    parser.add_argument("--text-file", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--remote", default="origin")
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
