# DEC-055 — Lane steps in commands, one session per PR

**Date:** 2026-12-27
**Status:** accepted

## Context
Every orchestrator session carried the lane steps, and Rule 14 switched to compact mode in the middle of a regular PR (improvement items 4 and 10).

## Options considered
- Leave it as it is.
- Change it as below (chosen).

## Decision
The `/review`, `/quick` and `/oversize` steps move into `commands/`. After a PR, the orchestrator suggests a new session. `handoff` is automatic only after 16 responses; `caveman` only on request. The threshold is a judgment, not measured.

## Reasoning
1. Agent instructions.
2. Trade-off: a long PR grows its context further before anything compacts.
3. Cheaper way: none.
4. Shorter orchestrator context and no mode switch inside a normal PR.

## Consequences
`orchestrator.md` went from about 24 KB to about 18 KB.
