# DEC-043 — Agent allow rules do not override the git denies

**Date:** 2026-12-24
**Status:** accepted

## Context
An agent's rules come after the global ones. Allows such as `git log *` and `git add *` let agents print `.env` files through git, and let the orchestrator stage everything.

## Options considered
- Remove the agents' git allows: their `git *` deny would then block the reads too.
- Repeat the denies at the end of each agent's bash block (chosen).

## Decision
Every agent ends its bash block with denies for secret files in `git diff` and `git log`, `--output` and redirects. The orchestrator also denies staging everything or a `.env` file, and forced branch changes. A test pins the result.

## Reasoning
1. Deterministic: permission rules.
2. Trade-off: the lines repeat in 15 files.
3. Cheaper way: none, because global rules cannot win over agent rules.
4. The developer can rely on these denies for every framework agent.

## Consequences
A new agent needs the same lines; the test fails without them. Command matching can still be bypassed by a script.
