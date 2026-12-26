# DEC-052 — Scope check, intake brief, deliberate faults, finding IDs

**Date:** 2026-12-26
**Status:** accepted

## Context
Improvement items 2, 6, 8 and 12 change agent and skill text. Four PRs would each need their own reviewer benchmark.

## Options considered
- One PR per item, as the plan says.
- One PR and one benchmark (chosen).

## Decision
`code-reviewer` checks scope; `architect` writes "must not happen" lines; a ticket gets an intake brief before the grill; `tdd` has a deliberate-fault check; reports may carry `id`, `status` and `closed_by`. Item 1 is dropped and item 5 deferred.

## Reasoning
1. Agent instructions: each needs judgment.
2. Trade-off: a drop in the benchmark cannot be traced to one item without more runs.
3. Cheaper way: this is it.
4. Fewer review rounds and shorter grills.

## Consequences
The reviewer's task message changed with the schema, so the benchmark is re-run after the merge. No benchmark case covers an over-engineered diff.
