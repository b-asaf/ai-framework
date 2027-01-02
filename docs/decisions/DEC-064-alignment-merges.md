# DEC-064 — Alignment merges and the size limit

**Date:** 2026-12-30
**Status:** accepted

## Context
A branch measured against its parent merged `dev` and was blocked at 585 lines that were mostly not its own. The merge commit's default message was also rejected.

## Options considered
- Raise the limit or skip the check for merges.
- Do not count lines that came in from a branch already on the remote (chosen).

## Decision
The gate subtracts, from the branch's changed lines, the lines a merged remote branch changed itself. The branch's own remote branch is not such a source. A real merge commit may keep git's message.

## Reasoning
1. It holds from any branch to any branch, with no setting.
2. Trade-off: lines are matched by file and text, so a matching own line can be left out once.
3. Cheaper way: an approval line per alignment, which soon becomes a habit.
4. The source branch met the limit when it was pushed.

## Consequences
A pull request can show lines from a branch its target does not have yet; the gate names that branch.
