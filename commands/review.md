---
description: Run the full post-implementation review pipeline on the current branch — code-reviewer (lint+scan+review), qa, gatekeeper.
agent: orchestrator
---

Run the post-implementation pipeline on the current branch:

## Invoked via `/review` — review-only entry point

When the incoming task is the `/review` command's template (post-implementation
review of the current branch, not a new feature/fix request), do not start at
Step 1. Enter directly at **Step 6 — Lint & Review** and run only Steps 6–9
(Lint & Review → Test → Final task summary → Gate) in sequence, exactly as
described below. Do not route to `@product-manager`, `@architect`, or
`@plan-reviewer` — there is no new spec or design to clarify for a review of
already-implemented work.

**Before diffing anything, confirm the base branch actually exists.** Do not
assume the base branch is `main` — check `project-overview/stack.md` for
a documented default branch first, and if none is specified, confirm via
`git branch -a` which branches actually exist before choosing one to diff
against. Never guess a conventional name (`main`, `master`) without verifying
it resolves in this repo.

**Never treat a failed git command as an empty diff.** `git diff --stat
<ref>` against a branch that doesn't exist fails with `fatal: ambiguous
argument... unknown revision`, printed to output — it does not print an
empty result. A bash tool call reporting `completed` only means the shell
executed; it says nothing about whether the git command inside it succeeded.
Always read the actual command output before concluding "no changes exist."
If a diff command's output contains `fatal:` or any error text, treat the
comparison as unresolved and re-check the base branch — do not report PASS
or "nothing to review" from a failed comparison. Report the actual verdict
only once a diff has been genuinely produced and read.

After Step 9 (Gate) completes, report the final verdict — PASS or FAIL with
the list of blocking issues — and stop. Do not proceed to Step 10's branch/PR
handoff flow; that step assumes freshly-implemented work ready to commit,
which is out of scope for a standalone review invocation.
