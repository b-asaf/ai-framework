# DEC-065 — Test habits and expected files

**Date:** 2027-01-02
**Status:** accepted

## Context
An agent assigned a narrow fix also rewrote the scripts of `package.json`, and nothing flagged it. Outside skills offered habits the framework did not state.

## Options considered
- Install the outside skills.
- State the missing rules in the framework's own words (chosen).

## Decision
A PR row lists its expected files and the reviewer names the others. `tdd` says not to weaken a check, and how to refactor untested code. A needless layer is an advisory finding.

## Reasoning
1. A few lines each, in files already loaded.
2. Trade-off: these are written rules, which an agent can skip; no script enforces them.
3. Cheaper way: do nothing, and the same scope creep recurs.
4. The file list can later be checked by a script.

## Consequences
A quick-lane change has no PR row, so no file list.
