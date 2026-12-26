# DEC-049 — The clean-code skills become references of code-standards

**Date:** 2026-12-26
**Status:** accepted

## Context
Eight `clean-code-*` skills were listed for every agent, though `code-standards` already routes to them (improvement item 11.1).

## Options considered
- Put their text into `code-standards`: DEC-028 rejected it, because it loads everything every time.
- Move them to `code-standards/references/` (chosen).

## Decision
Each becomes `skills/code-standards/references/<name>.md`, read only when its row applies. This supersedes the "clean-code skills stay separate" part of DEC-028.

## Reasoning
1. Agent instructions.
2. Trade-off: they are no longer suggested by their own name.
3. Cheaper way: none.
4. The developer has eight skills fewer to read past; loading stays selective.

## Consequences
The security keywords moved to the `code-standards` routing entry. `code-reviewer.md` names the new files, so it is included in the `tests/bench` re-run planned with step 3B.2.
