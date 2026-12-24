# DEC-042 — code-reviewer and qa follow the global bash rules

**Date:** 2026-12-24
**Status:** accepted

## Context
Both agents had their own `"*": ask`. It caused most of the prompts of a real task, and it turned the global denies into asks.

## Options considered
- Keep the ask: the developer sees every unlisted command, with constant prompts.
- Add more allows to each agent: a list that never ends.
- Remove the catch-all so the global rules apply (chosen).

## Decision
The catch-all and the `git -C` allows are removed. The headless runner adds `"*": deny` to its per-run copy, so headless runs stay as strict. The reviewer's inline PR comment section is removed, because `gh` is denied.

## Reasoning
1. Deterministic: permission rules.
2. Trade-off: in interactive sessions the reviewer now runs repository code, `node -e` and shell writes without asking.
3. Cheaper way: none that stops the prompts.
4. The developer can run a review without approving each command.

## Consequences
The reviewer is read-only by instruction and by its edit rules, not by its shell rules. Agent allows such as `git log *` still override global denies.
