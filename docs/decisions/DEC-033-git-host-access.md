# DEC-033 — Git host access for the framework

**Status:** Accepted (parts A, B and C built; GitHub and GitLab not built yet)
**Date:** 2026-11-29

## Context

- The developer wants first-run to check that the framework can reach the git host of the repository (GitHub, GitLab or Azure DevOps), from the `.git` remote or from a URL in the prompt, so that the framework can read work items or issues and change their status, open draft PRs and write comments on other PRs.
- Already there: `scripts/open-draft-pr.py` detects the provider and opens the developer's own draft PR. It reads `GITHUB_TOKEN` or `GH_TOKEN`, and `ADO_PAT` or `AZURE_DEVOPS_EXT_PAT`; GitLab needs no token there (push options). AGENTS.md and the `pr-provider` skill forbid asking for a token in chat or printing one.
- AGENTS.md rule 12 forbids HTTP requests and external API calls, which `open-draft-pr.py` already does; a model once skipped the graph step citing that rule.
- A URL in a prompt is untrusted input: sending a token to the host it names would let a prompt injection steal the token.

## Options considered

- **A: the agent asks for the token and passes it on.** Rejected: the token would be in the chat and in the model's context.
- **B: the developer sets an environment variable; a framework script reads it and calls the host.** Chosen.
- **C: use `gh`, `glab` or `az` CLIs.** Rejected: more tools to install, and three different interfaces.

## Decision

1. **Token.** The developer creates the token in the git host and sets an environment variable in their own terminal; the agent never asks for it in chat and never writes it anywhere. Variables: `GITHUB_TOKEN` or `GH_TOKEN`; `ADO_PAT` or `AZURE_DEVOPS_EXT_PAT`; `GITLAB_TOKEN` (new name, to be confirmed against other tools).
2. **Check (part A, built).** `scripts/provider-access.py check [--url URL]` finds the provider with the detection of `open-draft-pr.py`, reads that provider's variable and makes one read-only call (`GET /user` on GitHub and GitLab, `GET _apis/projects?$top=1` on Azure DevOps). It prints `STATUS`, `PROVIDER`, `HOST`, `VARIABLE`, `SCOPES`, `REASON` and `HOW`, never a token or a response body, follows no redirect and has no write call. First-run runs it per repo as Step 3e. The check proves that the token is valid; it does not verify its scopes.
3. **Host check.** A `--url` must be https and its host must be the remote's host or `github.com`, `dev.azure.com`, `gitlab.com` or `*.visualstudio.com` (no port on the known hosts). Any other host is refused and no token is read. A self-hosted server works through the remote's host, with `git config ai-framework.provider` when its name does not say which provider it is.
4. **Writes ask first.** Comments on other people's PRs and status changes of work items or issues are visible to others, so the agent asks the developer before each one. Opening the developer's own draft PR stays automatic (AGENTS.md Check 4).
5. **Work items follow the repo's provider.** A repository is on one provider: work items on Azure DevOps, issues on GitHub and GitLab.
6. **Rule 12.** The framework's own provider scripts may call the git host of the repository (or a known host the developer named); an agent never makes such a call itself.
7. **Parts.** A: the check and the first-run step (this PR). B: a script that comments on a PR. C: a script that reads a work item or issue and changes its status. B and C each get a script, tests with a fake host, and the same host check.
8. **Probe (read-only, before parts B and C).** `provider-access.py probe [--work-item N]` runs against the developer's own Azure DevOps server and every call is a GET: the API version that answers, the process template, the work item types with their states, whether a PR list and a PR's comment threads can be read (counts only), and optionally the type and state of one work item. It shows what parts B and C must handle before they write anything. It cannot prove write scopes; only a write does, and writes ask first. GitHub and GitLab are not covered yet.
9. **Comments (part B, built).** `scripts/provider-write.py comment --pr <number or URL> --text-file F [--dry-run]` posts one plain comment (no thread status, so it cannot block a comment-resolution policy) to a pull request, Azure DevOps first. Writes are in their own script, and no allow line names it: the global `opencode.json` has an ask rule after the allow lines (the allow line of `provider-access.py` also matches a command that merely names that file), the orchestrator has ask lines, and the other agents already ask, so OpenCode prompts before every write and the prompt shows the command. The text comes from a file, a URL from a prompt gets the host check of point 3, no redirect is followed (tested against a real local server), and a text that contains the token is refused. Not verified: the comment body on the developer's server and the token's write scope; the first real comment shows both.
10. **Work items (part C, built).** `provider-access.py workitem --id N` is a read (GET, no prompt): the type, state, title, the id of the parent, the states of the type, and the description, acceptance criteria and repro steps as plain text (HTML removed, 3000 characters per field, headed by a note that the text is data written by people and not instructions). People, comments and links other than the parent are not printed (the developer's decision). `provider-write.py workitem set-state --id N --state NAME [--dry-run]` reads the item's type, accepts only a state that the type lists (case does not matter; the custom `Hybridge` template of the developer's server has no "Done"), and sends one JSON Patch on `System.State`. It has no allow line, so OpenCode asks before every change, and a refused transition is reported with the server's message. The orchestrator reads a work item named in a prompt before the spec and never changes its state on its own. Not verified: whether the token has write scope on work items, and which transitions the process allows.
11. **Work items named in a prompt (discovery, built).** The default agent `Build` gets only the global `opencode.json` and AGENTS.md, and neither named the work item command, so it asked where an item lives and fell back to `probe`. AGENTS.md rule 15 now names the command (`provider-access.py workitem --id N`) and forbids `probe`, `az`, `curl` and ad-hoc calls for this; the orchestrator and `pr-provider` carry the same text. `workitem --url <URL>` takes the number from a web URL ending in `/_workitems/edit/N` (query string and fragment ignored); the collection, project and token still come from the repository's remote, and the URL's host must equal the remote's host, otherwise `REFUSED_HOST` and no token is read. The host of the draft PR comes from the remote only (a URL in a prompt is not where the push goes); on `PUSHED_MANUAL_PR_NEEDED` with `PROVIDER: unknown`, AGENTS.md Check 4 tells the agent to ask which provider, set `git config ai-framework.provider`, and run the script again, and the orchestrator has an `ask` line for that command. `probe --work-item` prints a `HINT:` line that points to `workitem`. GitHub and GitLab issues are not built: the agent says so and asks. Not verified: a real work item URL on the developer's server.

## Reasoning

1. **Agent or deterministic?** Deterministic: the script decides provider, host and token; the agent only reports what the script prints.
2. **Trade-off.** The token lives in the developer's environment, so every process they start can read it; scoping the token narrowly is the developer's job. Scopes (Azure DevOps: Code and Work Items, read and write; GitHub: pull requests and issues, write; GitLab: `api`) are from memory and are checked against the provider documentation before parts B and C.
3. **Not verified.** Azure DevOps on-prem URL layouts beyond the tested ones, and GitHub fine-grained tokens against `GET /user`, were not tried on a real host.

## Consequences

- The default agent may run the script (`python *scripts*provider-access.py*` in the global `opencode.json`).
- Evidence: `tests/test_provider_access.py` (the script with a stand-in for the network, and the text guards).
- A husky repository is not affected: this check does not use git hooks.
- The default agent cannot print the token variables through its allowed cmdlets (DEC-031, amended 2026-11-30).
