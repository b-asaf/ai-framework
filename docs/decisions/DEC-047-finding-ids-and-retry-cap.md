# DEC-047 — Review findings have IDs and the fix loop has a cap

**Date:** 2026-12-25
**Status:** accepted

## Context
Nothing limited the review, fix and review loop, and a finding could not be followed from one pass to the next (improvement plan, item 2).

## Options considered
- Count the cycles in code: the interactive flow has no program that runs it.
- Finding IDs plus a cap that the orchestrator applies (chosen).

## Decision
The orchestrator gives each blocking finding an ID, passes earlier findings on at every re-check, and stops after `reviewCycles` fixes of one finding (default 2).

## Reasoning
1. Agent instructions: matching a finding across passes takes judgment.
2. Trade-off: the cap can stop a legitimate multi-step fix; raise the key for that project.
3. Cheaper way: a cap without IDs cannot tell a new finding from a repeated one.
4. The developer is asked instead of paying for a loop.

## Consequences
The report schemas, `code-reviewer` and `qa` are unchanged: the reviewer's task message embeds its schema, and changing it needs a benchmark re-run (F45, F49 to F51). IDs in the schemas are done together with step 3B.2, which needs live runs anyway.
