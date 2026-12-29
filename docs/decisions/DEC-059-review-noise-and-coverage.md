# DEC-059 — Review noise measured; performance and OWASP 2025 added

**Date:** 2026-12-29
**Status:** accepted

## Context
Outside review guidance suggested that strict rules make a reviewer noisy. The benchmark had two clean cases with nothing to tempt a wrong block, and no performance reference.

## Options considered
- Loosen "any SOLID violation is BLOCKING" now.
- Measure first (chosen).

## Decision
Keep the severity rules. Add three benchmark cases, keep the blocking findings of each run, add `references/performance.md`, and renumber security to OWASP Top 10:2025.

## Reasoning
1. 30 runs on gpt-6.1-sol: 18 of 18 problems found, 2 of 12 clean runs blocked, both on `clean-guard-with-test`. The two new tempting cases were never blocked. Cost 3.49 USD.
2. Three more runs of that case were not blocked (0.36 USD). It was blocked 2 times in 6, and the reason is unknown.
3. Trade-off: the cases are small, so this does not show the rules are quiet on real diffs.
4. No benchmark case covers the performance or security references.

## Consequences
Follow-ups: use `review-feedback.md` (`/retro`) to find noisy rules; add missed bugs as benchmark cases; add a performance case.
