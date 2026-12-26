# DEC-051 — The transition plan is closed and step 3B.2 is deferred

**Date:** 2026-12-26
**Status:** accepted

## Context
Step 3B.2, `plan-reviewer` in the headless runner with a model-swap test, was the last open step. Its gate only decides whether to start the deferred step 3C.

## Options considered
- Build it: a schema, a runner role, designs with planted flaws and paid runs.
- Defer it (chosen).

## Decision
3B.2 is deferred. `plan-reviewer` keeps running interactively. The plan, the inventory and the session summary move to `docs/archive/`.

## Reasoning
1. Process decision.
2. Trade-off: no evidence that `plan-reviewer` works on another model.
3. Cheaper way: this is it.
4. No cost for a test whose result nothing uses.

## Consequences
Take 3B.2 up again if 3C is started or `plan-reviewer` has to change model family. The schema fields for finding IDs no longer wait for it.
