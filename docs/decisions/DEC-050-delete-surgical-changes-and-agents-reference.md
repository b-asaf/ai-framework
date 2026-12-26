# DEC-050 — `surgical-changes` and `AGENTS-reference.md` are deleted

**Date:** 2026-12-26
**Status:** accepted

## Context
One agent loaded `surgical-changes`, which repeats rule 10. Nothing loaded `AGENTS-reference.md` at run time (improvement items 11.4 and 11.5).

## Options considered
- Keep both: two copies that drift.
- Delete them (chosen).

## Decision
Both files are deleted. Rule 10 stays in `AGENTS.md`.

## Reasoning
1. Agent instructions.
2. Trade-off: the skill's advice on reading only what is needed is gone.
3. Cheaper way: none.
4. Less to keep in step.

## Consequences
The role table of `AGENTS-reference.md` is no longer a single page; step 5.4 decides whether the README needs one.
