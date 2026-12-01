#!/usr/bin/env python3
"""provider-access.py - check that the framework can reach the git host of a repository (DEC-033, part A).

Usage:
  python provider-access.py check [--repo PATH] [--remote origin] [--url URL]
  python provider-access.py probe [--repo PATH] [--remote origin] [--work-item N]   (Azure DevOps only so far)
probe is read-only (every call is a GET) and prints names and counts only: the API version that answers, the process
template, the work item types with their states, whether a PR list and a PR's threads can be read, and the type and
state of one work item. It cannot prove write scopes; only a write does.

The provider (GitHub, GitLab, Azure DevOps) comes from the remote, or from --url when the developer's prompt names a
URL. The detection is the one of open-draft-pr.py. A --url must be https, and its host must be the remote's host or
github.com, dev.azure.com, gitlab.com or *.visualstudio.com; any other host is refused and no token is read, because a
URL from a prompt is untrusted. The token is read from the environment only:
  GitHub        GITHUB_TOKEN or GH_TOKEN
  Azure DevOps  ADO_PAT or AZURE_DEVOPS_EXT_PAT
  GitLab        GITLAB_TOKEN
One read-only call proves that the token is valid (GET /user on GitHub and GitLab, GET _apis/projects on Azure DevOps).
The token is never printed, no redirect is followed (so it cannot reach a second host), and the response body is never
printed. Nothing is written on the git host.

Output, one "KEY: value" per line:
  STATUS: OK | NO_TOKEN | TOKEN_REJECTED | UNREACHABLE | REFUSED_HOST | UNKNOWN_PROVIDER | ERROR
  PROVIDER: github | gitlab | ado | unknown
  HOST: <host>
  VARIABLE: <the token variable>          SCOPES: <what the framework's writes will need; not verified by this check>
  REASON: <why>      HOW: <how the developer sets the variable>     (only when something is missing)
Exit code: 0 OK, 1 a token problem or an unreachable host, 2 refused or an error.
"""

import argparse
import base64
import importlib.util
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PROVIDER_SCRIPT = "open-draft-pr.py"
KNOWN_HOSTS = ("github.com", "dev.azure.com", "gitlab.com")
TOKEN_VARS = {
    "github": ("GITHUB_TOKEN", "GH_TOKEN"),
    "ado": ("ADO_PAT", "AZURE_DEVOPS_EXT_PAT"),
    "gitlab": ("GITLAB_TOKEN",),
}
SCOPES = {
    "github": "pull requests: read and write, issues: read and write (or the classic scope repo)",
    "ado": "Code: read and write, Work Items: read and write",
    "gitlab": "api",
}
HOW = (
    "Create the token in the settings of your git host with the scopes above, then set it in your own terminal (not in "
    "the chat) and restart OpenCode. PowerShell: [Environment]::SetEnvironmentVariable('{var}', '<your token>', 'User'). "
    "bash: add export {var}=<your token> to ~/.bashrc."
)
ADO_VERSIONS = ("7.1", "7.0", "6.0", "5.1")
TIMEOUT = 30
MAX_TYPES = 30
EXIT = {"OK": 0, "NO_TOKEN": 1, "TOKEN_REJECTED": 1, "UNREACHABLE": 1, "REFUSED_HOST": 2, "UNKNOWN_PROVIDER": 2, "ERROR": 2}


class AccessError(Exception):
    """The check ends with this status."""

    def __init__(self, status, reason, provider="unknown", host="", variable=""):
        super().__init__(reason)
        self.status, self.reason = status, reason
        self.provider, self.host, self.variable = provider, host, variable


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is an error, so the token is never sent to a second host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def get_json(url, headers):
    """(status code, parsed JSON or text). Code 0 means the host could not be reached. Never raises."""
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with OPENER.open(request, timeout=TIMEOUT) as response:
            raw, code = response.read().decode("utf-8", errors="replace"), response.status
    except urllib.error.HTTPError as error:
        raw, code = error.read().decode("utf-8", errors="replace"), error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return 0, str(error)
    try:
        return code, json.loads(raw)
    except ValueError:
        return code, raw


def load_provider_module():
    path = Path(__file__).resolve().parent / PROVIDER_SCRIPT
    if not path.is_file():
        raise AccessError("ERROR", f"{PROVIDER_SCRIPT} was not found beside this script; run `python setup.py --verify`")
    spec = importlib.util.spec_from_file_location("open_draft_pr", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git_value(module, repo, *args):
    code, out, _ = module.git("-C", str(repo), *args)
    return out if code == 0 else ""


def read_remote(module, repo, remote_name):
    url = git_value(module, repo, "remote", "get-url", remote_name)
    return module.parse_remote(url) if url else None


def parse_given_url(module, url):
    parsed = module.parse_remote(url)
    if parsed is None or parsed["scheme"] != "https":
        raise AccessError("REFUSED_HOST", "the URL must be an https URL of a git host; no token was read")
    return parsed


def check_host(parsed, remote):
    host = parsed["host"]
    if remote and parsed["netloc"] == remote["netloc"]:
        return
    if parsed["netloc"] == host and (host in KNOWN_HOSTS or host.endswith(".visualstudio.com")):
        return
    raise AccessError(
        "REFUSED_HOST",
        f"{host} is neither the host of this repository's remote nor a known git host (github.com, dev.azure.com, "
        "gitlab.com, *.visualstudio.com); no token was read",
        host=host,
    )


def pick_target(module, repo, url, remote_name):
    remote = read_remote(module, repo, remote_name)
    if url:
        parsed = parse_given_url(module, url)
        check_host(parsed, remote)
    elif remote:
        parsed = remote
    else:
        raise AccessError("ERROR", f"there is no '{remote_name}' remote and no --url: nothing to check")
    override = ""
    if remote and parsed["host"] == remote["host"]:
        override = git_value(module, repo, "config", "--get", "ai-framework.provider").lower()
    provider = module.detect_provider(parsed["host"], override, parsed["path"])
    if provider == "unknown":
        raise AccessError(
            "UNKNOWN_PROVIDER",
            f"cannot tell which git host {parsed['host']} is; if it is self-hosted, run once per repo: "
            "git config ai-framework.provider <github|gitlab|ado>",
            host=parsed["host"],
        )
    return dict(parsed, provider=provider)


def read_token(provider, env):
    for var in TOKEN_VARS[provider]:
        value = (env.get(var) or "").strip()
        if value:
            return var, value
    return TOKEN_VARS[provider][0], None


def ado_root(module, target):
    """The organization (or collection) URL that the Azure DevOps REST API starts from."""
    parts = [part for part in target["path"].split("/") if part]
    host = target["host"]
    if "_git" in parts:
        ado = module.parse_ado(host, target["path"], target["scheme"], target["netloc"])
        if ado:
            api_base, collection = ado[0], ado[1]
            return f"{api_base}/{collection}" if collection else api_base
    elif host == "dev.azure.com" and parts:
        return f"https://dev.azure.com/{parts[0]}"
    elif host.endswith(".visualstudio.com"):
        return f"https://{host}"
    raise AccessError(
        "ERROR", "cannot find the Azure DevOps organization in this URL; give a repository or work item URL",
        "ado", host,
    )


def verify_ado(module, target, token, repo, agent):
    root = ado_root(module, target)
    auth = base64.b64encode(f":{token}".encode("utf-8")).decode("ascii")
    headers = {**agent, "Authorization": f"Basic {auth}"}
    pinned = git_value(module, repo, "config", "--get", "ai-framework.adoApiVersion")
    code, data = 0, ""
    for version in ([pinned] if pinned else ADO_VERSIONS):
        code, data = get_json(f"{root}/_apis/projects?$top=1&api-version={version}", headers)
        if not (code == 400 and module.version_rejected(data)):
            break
    return code, data


def verify(module, target, token, repo):
    agent = {"User-Agent": "ai-framework"}
    if target["provider"] == "github":
        host = target["host"]
        api = "https://api.github.com" if host == "github.com" else f"https://{target['netloc']}/api/v3"
        headers = {**agent, "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
        return get_json(f"{api}/user", headers)
    if target["provider"] == "gitlab":
        return get_json(f"https://{target['netloc']}/api/v4/user", {**agent, "PRIVATE-TOKEN": token})
    return verify_ado(module, target, token, repo, agent)


def judge(module, code, data, target, var, token):
    provider, host = target["provider"], target["host"]
    if code == 0:
        reason = module.redact(f"{host} could not be reached: {data}", [token])
        raise AccessError("UNREACHABLE", reason, provider, host, var)
    if 300 <= code < 400:
        raise AccessError(
            "TOKEN_REJECTED", f"{host} answered with a redirect (HTTP {code}); redirects are not followed, so the token "
            "never goes to another host", provider, host, var)
    valid = code == 200 and (provider != "ado" or (isinstance(data, dict) and "value" in data))
    if not valid:
        raise AccessError(
            "TOKEN_REJECTED", f"{host} answered HTTP {code}: the token is invalid, expired or has no access",
            provider, host, var)


def run_check(module, args, env):
    target = pick_target(module, args.repo, args.url, args.remote)
    provider, host = target["provider"], target["host"]
    var, token = read_token(provider, env)
    if not token:
        raise AccessError("NO_TOKEN", f"${var} is not set in the environment", provider, host, var)
    code, data = verify(module, target, token, args.repo)
    judge(module, code, data, target, var, token)
    return provider, host, var


def quote_part(text):
    return urllib.parse.quote(text, safe="")


def ado_headers(token):
    auth = base64.b64encode(f":{token}".encode("utf-8")).decode("ascii")
    return {"User-Agent": "ai-framework", "Authorization": f"Basic {auth}"}


def ado_context(module, target):
    """(organization or collection URL, project, repository) of an Azure DevOps remote."""
    ado = None
    if "_git" in target["path"].split("/"):
        ado = module.parse_ado(target["host"], target["path"], target["scheme"], target["netloc"])
    if not ado:
        raise AccessError(
            "ERROR",
            "probe needs the remote of an Azure DevOps repository (a path with /_git/); run it inside the repository "
            "without --url",
            "ado", target["host"],
        )
    return ado_root(module, target), ado[2], ado[3]


def find_version(module, root, headers, pinned):
    """(api version that answered, status code, data); a version is skipped only on a version error."""
    versions = [pinned] if pinned else list(ADO_VERSIONS)
    for version in versions:
        code, data = get_json(f"{root}/_apis/projects?$top=1&api-version={version}", headers)
        if not (code == 400 and module.version_rejected(data)):
            return version, code, data
    return versions[-1], code, data


def make_getter(root, headers, version):
    def get(path):
        joiner = "&" if "?" in path else "?"
        return get_json(f"{root}/{path}{joiner}api-version={version}", headers)
    return get


def probe_process(get, project):
    code, data = get(f"_apis/projects/{quote_part(project)}?includeCapabilities=true")
    lines = [f"CALL project: HTTP {code}"]
    capabilities = data.get("capabilities") if isinstance(data, dict) else None
    template = (capabilities or {}).get("processTemplate") or {}
    if template:
        lines.append(f"PROCESS_TEMPLATE: {template.get('templateName', 'unknown')}")
    return lines


def probe_types(get, project):
    code, data = get(f"{quote_part(project)}/_apis/wit/workitemtypes")
    lines = [f"CALL workitemtypes: HTTP {code}"]
    items = data.get("value") if isinstance(data, dict) else None
    for item in [i for i in (items or []) if isinstance(i, dict)][:MAX_TYPES]:
        states = ", ".join(s.get("name", "?") for s in (item.get("states") or []) if isinstance(s, dict))
        lines.append(f"WORKITEM_TYPE: {item.get('name', '?')} | states: {states or 'not listed'}")
    return lines


def probe_pull_requests(get, project, repo):
    base = f"{quote_part(project)}/_apis/git/repositories/{quote_part(repo)}/pullrequests"
    code, data = get(f"{base}?searchCriteria.status=all&$top=1")
    lines = [f"CALL pullrequests: HTTP {code}"]
    found = data.get("value") if isinstance(data, dict) else None
    if not found or not isinstance(found[0], dict) or "pullRequestId" not in found[0]:
        lines.append("PULL_REQUEST: none found to read threads from")
        return lines
    code, data = get(f"{base}/{found[0]['pullRequestId']}/threads")
    lines.append(f"CALL threads: HTTP {code}")
    threads = data.get("value") if isinstance(data, dict) else None
    if isinstance(threads, list):
        lines.append(f"THREADS_ON_ONE_PR: {len(threads)}")
    return lines


def probe_work_item(get, project, item_id):
    code, data = get(f"{quote_part(project)}/_apis/wit/workitems/{int(item_id)}?fields=System.WorkItemType,System.State")
    lines = [f"CALL workitem: HTTP {code}"]
    values = data.get("fields") if isinstance(data, dict) else None
    if isinstance(values, dict):
        lines.append(f"WORK_ITEM: {values.get('System.WorkItemType', '?')}, state {values.get('System.State', '?')}")
    return lines


def run_probe(module, args, env):
    target = pick_target(module, args.repo, args.url, args.remote)
    host = target["host"]
    if target["provider"] != "ado":
        raise AccessError("ERROR", "probe is built for Azure DevOps only so far", target["provider"], host)
    var, token = read_token("ado", env)
    if not token:
        raise AccessError("NO_TOKEN", f"${var} is not set in the environment", "ado", host, var)
    root, project, repo = ado_context(module, target)
    headers = ado_headers(token)
    pinned = git_value(module, args.repo, "config", "--get", "ai-framework.adoApiVersion")
    version, code, data = find_version(module, root, headers, pinned)
    judge(module, code, data, target, var, token)
    get = make_getter(root, headers, version)
    lines = [f"API_VERSION: {version}"]
    lines += probe_process(get, project) + probe_types(get, project) + probe_pull_requests(get, project, repo)
    if args.work_item:
        lines += probe_work_item(get, project, args.work_item)
    lines.append("WRITE_SCOPES: not verified; only a write proves them, and parts B and C ask before each write")
    return "ado", host, var, lines


def dispatch(module, args, env):
    if args.command == "probe":
        return run_probe(module, args, env)
    provider, host, var = run_check(module, args, env)
    return provider, host, var, []


def emit(status, provider="unknown", host="", variable="", reason=""):
    print(f"STATUS: {status}")
    print(f"PROVIDER: {provider}")
    if host:
        print(f"HOST: {host}")
    if variable:
        print(f"VARIABLE: {variable}")
        print(f"SCOPES: {SCOPES.get(provider, '')}")
    if reason:
        print(f"REASON: {reason}")
    if status in ("NO_TOKEN", "TOKEN_REJECTED"):
        print(f"HOW: {HOW.format(var=variable)}")


def parse(argv):
    parser = argparse.ArgumentParser(description="Check that the framework can reach the git host of a repository.")
    parser.add_argument("command", choices=["check", "probe"])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--url")
    parser.add_argument("--work-item", type=int)
    return parser.parse_args(argv)


def main(argv=None, env=None):
    args = parse(argv)
    env = os.environ if env is None else env
    try:
        module = load_provider_module()
        provider, host, var, extra = dispatch(module, args, env)
    except AccessError as error:
        emit(error.status, error.provider, error.host, error.variable, error.reason)
        return EXIT[error.status]
    emit("OK", provider, host, var)
    for line in extra:
        print(line)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
