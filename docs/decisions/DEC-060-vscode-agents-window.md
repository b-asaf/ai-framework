# DEC-060 — First support for the VS Code Agents window

**Date:** 2026-12-29
**Status:** accepted

## Context
The developer wants to use the VS Code Agents window with the Copilot harness, and keep OpenCode. None of the framework loaded there, and the permission rules in `opencode.json` do not apply there.

## Options considered
- A second copy of the rules in VS Code settings.
- A `preToolUse` hook that reads `opencode.json` (chosen).

## Decision
`scripts/copilot_setup.py` writes the hook and links the skills and `AGENTS.md` into `~/.copilot`; `--remove` undoes it. Agents and commands follow in a second change.

## Reasoning
1. The rules stay in one place.
2. Trade-off: the hook matches text. `bash -c`, scripts and PowerShell aliases can get around it, and a hook that times out does not block. Per-agent limits are not applied.
3. Cheaper way: rely on the editor's approval prompts, which auto-approval removes.
4. Hooks in VS Code are new, so each machine verifies a blocked call before relying on them.

## Consequences
Open: agents and commands; a live check of the hook; `tests/test_benchmark.py::test_rows_are_scored` is over the complexity limit; OpenCode Desktop failed with "Unable to retrieve session" in a folder holding several repositories.
