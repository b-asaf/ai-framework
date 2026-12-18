# DEC-036 — A follow-on improvement plan, separate from the transition plan

**Status:** Proposed
**Date:** 2026-12-18

## Context

- A review of ai-framework v1.9.0 against four repositories (agentcraft, workshop, SSSF, Moshe) produced 17 improvement points. Step S.1 of `docs/transition-plan.md` already says that ideas from other repositories wait until the plan is finished.
- Step 4.5 (the soak) measures the current framework over 5 real PRs, and decision #24 ties the 2.0.0 release to its verdict. Changing agents, skills or the orchestrator during the soak would change what is measured.
- Some points repeat steps the plan already has: the baseline comparison (4.5), the gatekeeper tier decision (3A.4, 4.5), protected paths (3A.2, 3C.1) and the docs cleanup (5.1, 5.2).

## Options considered

- **A. Merge all points into `transition-plan.md`.** One document, but it reopens phase gates, delays 2.0.0, and edits a 123 KB file that every step already touches.
- **B. A separate follow-on plan, with the overlapping points folded into the existing steps.** The soak stays clean, there is one home per idea, and the plan has a start condition.
- **C. Do nothing until the transition plan is finished.** No conflicts, but the soak would not collect the data the points need (hops, cycles, Rule 14 count).

## Decision

Option B.

1. `docs/improvement-plan.md` is the follow-on plan. It starts after the 4.5 verdict is recorded in DEC-015 and 4.6 tags 2.0.0.
2. Step S.1 points to it. Step 4.5 also records agent hops, review-fix cycles, cost, tokens and the Rule 14 response count per PR, and may repeat 2-3 tickets as `/quick` or as a bare model in a clean clone. Framework files stay frozen during the soak.
3. Step 5.2 keeps `docs/improvement-plan.md` until it is finished, and the archive of `transition-plan.md` and `session-summary.md` is decided in that plan.
4. Section 10 of the transition plan lists this plan among those that may change `skills/`, `commands/`, `instructions/`, `scripts/` and the agent set, each only through a committed DEC.
5. Every item of the follow-on plan gets its own DEC before its change.

## Reasoning

1. **Agent or deterministic?** This is a process decision, so it is documented. The items it creates move more judgment into code (`gate-check.py`, the conditional `plan-reviewer` trigger, the retry cap).
2. **Trade-off.** Two documents instead of one, in return for a clean soak and an unchanged release gate.
3. **Cheaper way?** Folding the overlapping points into 4.5, 5.2 and S.1 costs a few lines and avoids a second experiment.
4. **What the developer can now do.** Start the DEC batch and the unwired pilots during the soak, and begin wave 1 on a known day.

## Consequences

- `docs/transition-plan.md` changes in five places (S.1, 4.5, 5.2, decision #26, section 10). The pinned text of decision #24 is untouched, so `tests/test_release_gate_text.py` keeps passing.
- `docs/improvement-plan.md` carries its own status tracker and handoff. Update the tracker in every PR of the plan.
- Open: whether any item needs its own entry in section 9 of the transition plan. Decide when its DEC is written.
