# DEC-032 — Husky repositories have no framework push gate

**Status:** Accepted
**Date:** 2026-11-29

## Context

- bta-frontend has `core.hooksPath` set to `.husky/_`, so git ignores `.git/hooks` there and the framework's `pre-push` launcher never runs. `python setup.py --install-hooks` refuses such a repository (`_repo_hooks_dir`).
- The developer's position: husky is bta-frontend's own decision, other repositories may do the same, and it is not mandatory. The framework writes no husky files (2026-11-26) and the developer handles anything in a project by hand.
- The `git-hooks` skill said to warn at every task handoff when hooks are not installed, which would repeat forever in such a repository.
- `agents/gatekeeper.md` says that code checks the dependency trailer, the quick-lane limits, diff size and build-verify at push, so the gatekeeper does not check them.

## Options considered

- **A: the framework writes the husky lines for the developer.** Rejected by the developer: no husky files.
- **B: the framework edits `.husky/`.** Rejected for the same reason.
- **C: accept the case.** Chosen.

## Decision

1. A repository with `core.hooksPath` (husky, lefthook or similar) has no framework push gate. That is the project's own choice and is accepted.
2. The framework writes and edits no hook-manager files and does not ask the developer to change them. The `git-hooks` skill says once, in the first-run summary, that the gate is missing, records it under `## Git hooks` in `project-overview`, and does not repeat it at handoffs.
3. The agent-side `build-verify` loop and the git host's branch policy (DEC-029) still apply there.

## Reasoning

1. **Agent or deterministic?** Whether a hook runs is a fact of the repository's git config. The text only reports it.
2. **Trade-off.** In such a repository nothing checks the dependency approval trailer, the quick-lane limits, the diff size, or the lint and test commands at push. The gatekeeper skips those facts because it assumes code checks them, so they are unchecked. This is a known gap, accepted for now; closing it means the gatekeeper checking them itself when the repository has no gate, which is a separate change to an agent file.
3. **Not tested.** A husky hook that calls the framework's launcher by hand might work. It was not tried, and the framework does not suggest it.

## Consequences

- The 4.5 soak on bta-frontend does not exercise the push gate; bta-backend does.
- Evidence: `tests/test_skill_invocation.py` (the `git-hooks` text and this record) and `tests/test_setup_hooks.py` (`--install-hooks` refuses a repository with `core.hooksPath`).
