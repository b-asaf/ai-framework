# DEC-038 — Agents may edit any file of a project; sensitive files ask or are denied

**Status:** Accepted
**Date:** 2026-12-21

## Context

- The global `edit` rule was `"*": "ask"`. Agents without their own edit map (Build, `explore`, `general`) therefore asked for every file edit. A replay of the project-c sessions since 2026-11-29 found 596 edit and write calls by Build, of which 576 would ask under that rule (the replay does not know "Allow always" answers).
- The six implementers already allow every edit and ask only for dependency manifests and lockfiles (their own maps).
- The developer's guideline: agents may update any file that is relevant to the task. The developer's second rule: the framework never reads, prints or stores a token or a secret, and an edit can write one into a file.

## Options considered

- **A. Keep `ask` and answer "Allow always".** Leaves no record: the OpenCode `permission` table has 0 rows and the place where "always" lives is unknown. It may also override later denies (inferred).
- **B. Allow every edit, no exceptions.** Simplest, but an edit of a manifest bypasses the dependency rule (AGENTS.md: dependency changes need approval), and an edit under `.git/` can plant a hook.
- **C. Allow every edit, with an ask for sensitive files and a deny for `.git/` and secret files.** Chosen.

## Decision

Option C. In `opencode.json` the `permission.edit` map is now:

1. `"*": "allow"`, first (the validator requires the catch-all first).
2. Ask for the dependency manifests and lockfiles (the list of the implementers' maps, kept equal by a test), `.ai-framework.json`, CI and hook files (`.github`, `.husky`, `azure-pipelines*`) and the live framework's own `agents/`, `AGENTS.md` and `opencode.json` (a worktree such as `ai-framework-new` is not matched).
3. Deny for `.git/` and for secret files: `.env`, `.env.*`, `.npmrc`, `*.pem`, `*.key`, `*.jks`, `*.p12`, `id_rsa*`, `.git-credentials`.
4. The earlier allows stay last, so they win: `.env.example`, `.ai-framework/`, `CONTEXT.md` and `_opencode.json`.

`tests/test_edit_permissions.py` pins the order and applies the rules to synthetic paths.

## Reasoning

1. **Agent or deterministic?** Deterministic: permission rules decide, no agent judgment.
2. **Trade-off.** Far fewer prompts, in return for Build changing any file that is not on the list. The reviewer still sees every diff, and the manifest and framework-file asks keep the two rules the developer already set.
3. **Cheaper way?** Option A needs no change, but it hides what is allowed and its effect on later denies is unknown.
4. **What the developer can now do.** Run Build without a prompt on every edit, and still be asked about manifests, CI files and the live framework.

## Consequences

- `opencode.json` is a frozen file during the 4.5 soak. Like DEC-034 and DEC-035 this is a permission fix, and the soak notes it. After pulling, restart OpenCode.
- The implementers' own `"*": allow` map comes after the global rules and overrides the new denies for them (same merge order as the bash rules, F20; inferred for edit). A separate change removes their maps so the global rules apply.
- The global `"write": "allow"` line has no effect (F75, verified for agent files), so writes follow the edit rules. The paths of `apply_patch` calls are not visible in the session data.
- `*.env.*` also matches names such as `config.env.ts`; the `.env.example` allow stays.

## Amendment (2026-12-21): the implementers' own maps are removed

`api`, `backend`, `db`, `frontend`, `frontend-error-fixer` and `ui` had an `edit` map and a `write` map of their own, line for line the same: `"*": allow` and an ask for twelve dependency manifests and lockfiles. A map of an agent comes after the global rules (F20, verified for bash; the order of the edit rules was read with `opencode debug agent`), so it overrode the denies above for these six agents. Both maps are removed and the global `edit` rules apply to them. The manifest asks are in the global list, so nothing is lost there. What changes for these agents: `.ai-framework.json`, CI and hook files and the live framework's own files now ask, `.git/` and secret files are denied. The `write` key has no effect in 1.19.3 (F75), so only the `edit` rules count.

The drift test of DEC-028 (`tests/test_agent_set.py`) compared the ask lines of the six, which were the manifest asks of the removed maps. It now compares their `bash:` blocks: five are identical and `backend` adds `git status *`, `python -m unittest`, `python -m unittest *` and `python -m lizard *`.
