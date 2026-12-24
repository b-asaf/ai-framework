# DEC-040 — Shell commands run by default; risky ones ask or are denied

**Date:** 2026-12-24
**Status:** accepted

## Context
Most shell commands prompted. The developer wants to be asked as little as possible, and found long permission lists hard to justify.

## Options considered
- Keep ask by default: nothing new runs unseen, but constant prompts.
- Allow by default with a long deny list: closes more paths, but is hard to maintain and command matching can still be bypassed.
- Allow by default with a short list (chosen).

## Decision
The global `permission.bash` in `opencode.json` starts with `"*": "allow"`, then asks, then denies, so an ask never weakens a deny. Redundant allow lines are removed. This replaces the ask-by-default rule of plan decision #3.

## Reasoning
1. Deterministic: permission rules, no agent judgment.
2. Trade-off: launchers (`node -e`, `python -c`, `powershell`) and shell writes run unasked, and can get around the denies and the edit asks. The lists guard against accidents, they are not a security boundary.
3. Cheaper way: no list at all would allow push, discarding work and printing secrets.
4. The developer can run Build and the implementers with far fewer prompts.

## Consequences
An agent's own rules still override the global ones. `code-reviewer` and `qa` keep their own catch-all ask, which turns the global denies into asks for them. Per-agent fixes follow in the next change.
