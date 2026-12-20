# DEC-037 — Gemini is an optional extension, not part of the 2.0.0 gate

**Status:** Accepted
**Date:** 2026-12-19

## Context

- The transition plan names three model families (Claude, GPT, Gemini) in step 2.5, the Phase 2 gate, step 3B.1 and the section 7 criterion, and decision #24 says the Gemini decision comes before the 2.0.0 tag.
- No Gemini model was available in any benchmark (E9, E12), so the model swap was never shown for that family, and decision #13 has been open since 2026-11-14.
- On 2026-12-19 the developer decided to move the Gemini question out of the release path and make it the last item of the plans.

## Options considered

- **A. Keep it open and decide before the tag.** Honest, but the decision cannot be tested and blocks 2.0.0 for a family no configured provider offers.
- **B. Waive it for 2.0.0 and record a waiver.** The gate text stays as written and carries a standing exception.
- **C. Make it an optional extension outside every gate.** The gate text says what is actually shown. Chosen.

## Decision

Option C.

1. Step 2.5, the Phase 2 gate, step 3B.1, the section 7 criterion and the release gate of decision #24 cover the Claude and GPT families.
2. Decision #13 is closed by decision #27 of `docs/transition-plan.md`.
3. Gemini is the last item of both plans: "Optional extension: Gemini family" in `docs/transition-plan.md` and an `Optional` bullet and tracker row 13 in `docs/improvement-plan.md`. It is done when a provider offers a Gemini model: add it to `execution/policy.json` as experimental, run the reviewer and `qa` benchmarks with it as a candidate, and record the evaluation.
4. `tests/test_release_gate_text.py` pins the new wording of decision #24 and of decision #27.

## Reasoning

1. **Agent or deterministic?** A process decision, so it is documented and pinned by a text test. Nothing runs differently.
2. **Trade-off.** The cross-family claim is now shown for two of the three families that `policy.json` knows. In return, 2.0.0 no longer waits on something that cannot be tested.
3. **Cheaper way?** A waiver (option B) would keep the old wording and add an exception to explain. Changing the wording is shorter.
4. **What the developer can now do.** Tag 2.0.0 on the evidence that exists, and add Gemini the day a provider offers it.

## Consequences

- `docs/transition-plan.md` changes in eight places (step 2.5, the gate bullet, step 3B.1, section 7, decisions #13 and #24, the new decision #27, the optional section). `docs/decisions/DEC-015-deterministic-verification.md` loses its Gemini sentence.
- The "no Claude-only assumption" criterion still holds, with two families shown.
- No framework file, agent, skill or script changes. The soak freeze is not touched.
