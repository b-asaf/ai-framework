# DEC-056 — A project's own skills and docs, and no `[XXX]`

**Date:** 2026-12-27
**Status:** accepted

## Context
The framework is meant to be language-agnostic. A project may carry its own skills and docs, and OpenCode does not find the skills of a repo inside a workspace folder. `[XXX]` marked an unfinished overview.

## Options considered
- A language pack in the framework (improvement item 7).
- List each project's own material and read it by path (chosen).

## Decision
First-run records the project's skills and docs in `stack.md`. The project wins on code style, patterns and architecture; the framework wins on permissions, git and secrets. First-run writes `stack.md` last, so a missing or empty file means it is due; `[XXX]` checks are removed.

## Reasoning
1. Agent instructions.
2. Trade-off: a half-filled `stack.md` written by hand is now accepted.
3. Cheaper way: none.
4. Project conventions apply without a framework change.

## Consequences
Projects set up before need one `/first-run` to list their material.
