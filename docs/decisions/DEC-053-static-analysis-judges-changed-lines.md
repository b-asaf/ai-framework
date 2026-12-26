# DEC-053 — Static analysis judges changed lines

**Date:** 2026-12-27
**Status:** accepted

## Context
`static-analysis.py` judged whole files, so an old finding in a touched file blocked an unrelated PR (improvement item 3).

## Options considered
- Keep whole files and let the reviewer judge scope: the script still says FAIL.
- Filter by changed lines in code (chosen).

## Decision
A complexity warning fails only when its function holds a changed line. Duplication fails when new duplication is over 10% of the changed lines; a clone side counts when at least half of it changed. `--all` judges whole files. The ESLint ruleset of item 3 is not built: the framework stays language-agnostic and runs the project's own linter.

## Reasoning
1. Deterministic.
2. Trade-off: editing one line of an already complex function still fails it.
3. Cheaper way: none.
4. Unrelated legacy code no longer blocks a PR.

## Consequences
Without a base branch it falls back to whole files and says so.
