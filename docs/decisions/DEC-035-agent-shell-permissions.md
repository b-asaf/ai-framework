# DEC-035 — Shell permissions of the agents

**Status:** Accepted
**Date:** 2026-12-16

## Context

- In a task flow, `frontend` asked for read-only PowerShell: `echo` banners, `Get-Content`, `Select-String`, `Get-ChildItem`, `Where-Object`, `Select-Object`. The developer chose "Allow always" several times and the prompts came back.
- Verified (a fake config home, `opencode debug agent`, no model call; each command judged by a matcher of our own on OpenCode's resolved rules): `frontend` has its own `"*": ask` after the global rules, so every one of those commands asks. Without that line the global read-only allows apply. `echo` and `Where-Object` are in no list.
- Verified the same way: the orchestrator's own `Get-Content *`, `Select-String *` and `Get-ChildItem *` allows come after the global secret denies (F20), so `Get-Content .env` and `Get-ChildItem env:` are allowed for it.
- Verified the same way: `Write-Output hi > out.txt` and `Get-Content a.txt > b.txt` are allowed, which writes a file without an edit permission.
- AGENTS.md rule 1 and the orchestrator said that a chained command never matches an allow rule. F54 says OpenCode checks each part separately, and the prompts list each part.
- The `permission` table of OpenCode's database has no rows, so "Allow always" is not kept there. Where it is kept was not found.

## Decision

1. What the framework does without asking the developer, what asks, and what never runs:

| Area | Without asking | Asks | Never |
|---|---|---|---|
| Reading | `read`, `glob` and `grep` tools; read-only cmdlets and filters; `echo` | files outside the repository, except the framework folder | `.env` files, environment variables, the registry, tokens |
| Editing | source files inside the approved PR row | manifests, lockfiles, `.ai-framework.json`, anything outside the PR row | writing files through a shell redirect |
| Running code | framework scripts; lint, format and test from `.ai-framework.json`; the test runners of `backend` and `qa` | any other command that runs project code | none |
| Git | status, log, diff; a new branch and the commit (orchestrator only); push and draft PR only through `open-draft-pr.py` | none | merge, rebase, reset, force push, branch delete, ready, merging a PR |
| Git host | read a work item | a comment on a PR; a work item state change, each time | a token in chat or in output |
| Network and packages | none | dependency changes (rule 3); installs and `npx` downloads; web research after the developer's yes (rule 12) | an agent's own `curl` or `az` calls |
| Process | none | spec, HLD and PR breakdown; the branch question off the base branch | `/quick` and `/oversize` unless the developer declares them |

2. The six implementers drop their own bash catch-all and use the global shell list. Unknown commands still ask there.
3. The global list gains `echo *` and `Where-Object *`, and denies `* > *` and `*>>*` after the secret denies.
4. The orchestrator repeats the secret and redirect denies at the end of its own block, as it repeats the git denies (F20, DEC-017).
5. `code-reviewer` and `qa` keep their own `"*": ask`: the runner turns it into a deny in the per-run copy (F78). `tests/test_agent_shell_permissions.py` names them as the only exceptions.
6. AGENTS.md rule 1 and the orchestrator say "prefer one command per call" and give the F54 reason.

## Reasoning

1. An agent's own catch-all overrides the global rules (F20), so a global allow list only helps an agent that has none.
2. A test that merges the global and the agent rules in order is the only check of what an agent really gets. Reading each file alone missed the orchestrator.
3. Permissions are a guardrail against model mistakes, not a security boundary.

## Not verified

- A real session after the change: whether the prompts are gone, and what "Allow always" stores and for how long.
- `echo hi >file` without spaces and case variants such as `eNv:` still pass. A script allow with a redirect, such as `python .../graph.py ... > file`, matches an agent allow after the global deny.
- The orchestrator now rejects a commit message or PR body that contains `env:` (three cases) or a space-padded `>`; it has to reword.
- `code-reviewer` and `qa` keep their own `"*": ask` after the global denies, so in an interactive session a secret read asks instead of being denied. The runner denies it in headless runs. Left to a later step.

## Consequences

- Evidence: `tests/test_agent_shell_permissions.py` and `tests/test_shell_permissions.py`. `tests/test_agent_permissions.py` was adjusted because `backend` no longer has its own catch-all (`qa` keeps it).
- The `"*": ask` of an agent is a decision to record, not a default.
