# DEC-061 — A work item's state follows the work

**Date:** 2026-12-29
**Status:** accepted

## Context
A state changed only when the developer asked, and then OpenCode asked again. The developer wants a named work item to show its real status.

## Options considered
- Allow every `set-state` without a prompt.
- Allow only a phase, and let the script pick the state (chosen).

## Decision
`set-state --phase started|review` runs without a prompt. It moves forward only and never picks a completed or removed state. `--state` still asks.

## Reasoning
1. The limit is in code, not only in an instruction.
2. Trade-off: `review` uses a state named "review", else the resolved one, which may not suit every team. A type with neither stays as it is.
3. Cheaper way: allow the whole command, which would let an agent close items unasked.
4. Azure DevOps only. Jira and GitHub or GitLab issues are not built.

## Consequences
Also open, recorded here: VS Code Agents window support was stopped because the organization turned `chat.useHooks` off; `tests/test_benchmark.py::test_rows_are_scored` is over the complexity limit; OpenCode Desktop showed "Unable to retrieve session" in a folder holding several repositories.
