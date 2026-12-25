# DEC-048 — The model assignment matrix is removed

**Date:** 2026-12-25
**Status:** accepted

## Context
`MODEL-ASSIGNMENT-MATRIX.md` repeated the models in `execution/policy.json` and the profile, by hand, and tests kept the copies equal (transition plan step 4.3).

## Options considered
- Generate the matrix: a third file to keep current.
- A printed view: the two JSON files are already readable.
- Remove it (chosen).

## Decision
The validator reads its model catalog from `execution/policy.json`. The matrix and its sync tests are gone. DEC-011 is superseded.

## Reasoning
1. Deterministic: data read by code.
2. Trade-off: the written reasons for each assignment remain only in Git history and the decisions.
3. Cheaper way: none.
4. A model change edits one place less.

## Consequences
Two rules from the matrix still hold: a model that appears in the live list is never adopted by itself, and a model enters a default assignment only after an evaluation and its own decision.
