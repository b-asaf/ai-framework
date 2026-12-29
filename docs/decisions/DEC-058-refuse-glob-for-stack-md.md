# DEC-058 — Refuse a glob for `stack.md`

**Date:** 2026-12-29
**Status:** accepted

## Context
AGENTS.md Check 1 says to read `stack.md` by its full path (DEC-045). An agent still globbed for it, got "No files found" and asked to run first-run again on a project that had the file.

## Options considered
- Stronger wording in AGENTS.md.
- A permission rule that refuses the glob (chosen).

## Decision
`opencode.json` denies a glob whose pattern names `stack.md`. `/retro` says that a skipped written rule needs a check.

## Reasoning
1. Four lines of configuration.
2. Trade-off: a broad pattern such as `**/*.md` is not covered.
3. Cheaper way: more wording, which was already there and was skipped.
4. The same method fits other rules that are only written.

## Consequences
The rule holds in OpenCode only.
