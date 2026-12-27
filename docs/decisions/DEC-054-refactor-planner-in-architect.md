# DEC-054 — Fold refactor-planner into architect

**Date:** 2026-12-27
**Status:** accepted

## Context
Both produce plans and run on the same model (improvement item 9).

## Options considered
- Leave it as it is.
- Change it as below (chosen).

## Decision
`architect` has a refactor section; the `refactor-planner` agent, its profile entry and its independence row are removed.

## Reasoning
1. Agent instructions.
2. Trade-off: `architect` is longer on every design request.
3. Cheaper way: none.
4. One agent fewer to choose between.

## Consequences
`plan-reviewer` still differs in family from `architect`.
