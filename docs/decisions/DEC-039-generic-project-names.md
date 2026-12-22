# DEC-039 — Real project names and a user name are replaced by generic ones

**Status:** Accepted
**Date:** 2026-12-22

## Context

- The repository is public. Its decisions, plan, CHANGELOG and tests named the real projects the framework was used on, and one test carried the developer's Windows user name.
- The decisions say what happened in those projects (a husky repository, an untracked binary at a repository root, a permission prompt). The names add nothing to those reasons.
- Step 0.2 of `docs/transition-plan.md` already requires that this repository holds no project names.

## Options considered

- **A. Leave the names.** Nothing to do, but the names stay readable on a public page.
- **B. Replace the names in the current files only.** Chosen.
- **C. Also rewrite git history and force-push.** Removes older file versions from `main`, but changes every commit hash that the decisions and CHANGELOG quote, and clones and forks keep the old data.

## Decision

Option B.

1. In every tracked text file the names of the real projects become `project-a` to `project-d`: `project-a` and `project-b` are the frontend and the backend of one product (only `project-a` has husky), `project-c` is a second product, `project-d` is a proof of concept. A Windows user name becomes `user`, and a project folder name becomes `projects`.
2. The mapping from the real names to these is kept in a private file outside the repository and is never committed.
3. Historical decisions change only in these names. Their meaning, dates and numbers stay.
4. Git history is not rewritten.

## Reasoning

1. **Agent or deterministic?** A scripted replacement with a leftover check: it changes nothing if any term remains.
2. **Trade-off.** Older commits still contain the names. In return every hash quoted in the decisions stays valid.
3. **Cheaper way?** Option B is the smallest change that makes the current files clean.
4. **What the developer can now do.** Share the repository and its pages without project names.

## Consequences

- Eleven files change. No code or test logic changes: the tests that used the names only matched on the shape of a path.
- A check that stops the names coming back (a pre-push check that reads the private mapping file when it exists) is a separate change.
