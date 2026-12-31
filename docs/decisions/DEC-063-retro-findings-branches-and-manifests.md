# DEC-063 — First `/retro` findings: branch switching and the manifest check

**Date:** 2026-12-30
**Status:** accepted

## Context
The orchestrator could not switch to an existing branch and used `git checkout -B`, which reset it; its `git checkout -b` allow rule evidently matched `-B` too. A scripts-only `package.json` change demanded a dependency approval. `/retro` notes for the framework ended up as branches in a project and in the live framework folder.

## Options considered
- Deny `git checkout -B` next to the allow rule: it would likely also deny `-b` where case is ignored.
- Use `git switch`, with the long `--create` (chosen).

## Decision
The orchestrator may run `git switch <branch>` and `git switch --create`, with no flags. A `package.json` that changes only scripts, other than install scripts, needs no approval. `/retro` prints framework notes and creates nothing.

## Reasoning
1. The long option cannot be confused with a forcing one.
2. Trade-off: a script can itself fetch and run a package, and that no longer needs a trailer.
3. Cheaper way: a written warning, which a skipped rule shows is not enough.
4. Permission prompts are left as they are until there is data on which repeat.

## Consequences
Other agents' rules are unchanged.
