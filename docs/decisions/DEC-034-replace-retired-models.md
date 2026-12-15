# DEC-034 — Replace the models that Copilot no longer offers

**Status:** Accepted
**Date:** 2026-12-15

## Context

- Sessions with `architect` returned an empty result, and `code-reviewer` failed with `ProviderModelNotFoundError`. A fresh session and a new agent name made no difference.
- `python tools/validate_framework.py --live-models` reported exactly three agents whose model is not in the live `opencode models` output: `architect` and `refactor-planner` (`github-copilot/gpt-6-astra`) and `code-reviewer` (`github-copilot/gpt-5.6-terra`). The other twelve agents use listed models and worked.
- The live list of the developer's Copilot login has 13 Claude and GPT models. The models are set only in `execution/profiles/default.json` (the agent files have no `model:` line), and `execution/routing.json` is generated from it.
- Policy: a model enters a default assignment only after evaluation and its own DEC (MODEL-ASSIGNMENT-MATRIX, section 7).

## Decision

1. `architect`, `refactor-planner` and `code-reviewer` use `github-copilot/gpt-6.1-sol`. The developer chose it from the live list.
2. `routing.json` is regenerated; the matrix marks the two retired models and lists the new assignments.

## Reasoning

1. **Family.** `plan-reviewer` (Claude) checks the two planners, and `gatekeeper` (Claude) checks `code-reviewer`, which also reviews six Claude producers. All three must stay outside the Claude family, so a GPT model is needed. The independence check of the validator stays green.
2. **Policy.** `gpt-6.1-sol` is `experimental` with an evaluation record (E12, `tests/bench/model-routing-evidence.md`), so a profile may use it and `policy.json` needs no new entry.
3. **Evidence.** In E12 the model found every bug it produced a report for and blocked no clean diff. That covers the reviewer role only. For `architect` and `refactor-planner` there is no evaluation of any model.
4. **Not chosen.** `gpt-6-luna` found 7 of 15 bugs and blocked 5 of 6 clean diffs (F57). `gpt-5.6-sol` is approved but costs about twice as much as `gpt-6.1-sol` and is already the model of `qa`. `gpt-6.1-terra`, `gpt-6.2-sol` and the MAI models are not in `policy.json` and have no family or status.
5. **Not verified.** The quality of `gpt-6.1-sol` as architect and refactor planner. The first real `architect` run after the merge shows it.

## Consequences

- The policy entries of `gpt-6-astra` and `gpt-5.6-terra` stay: `policy.json` is a curated catalog, not a mirror of the live list, and the live check applies to assigned models.
- Follow-ups, as plan rows: run `--live-models` in `setup.py --verify`, a command that changes a model in one step, and a matrix table generated from the profile.
- Evidence: `python tools/validate_framework.py --live-models` reports no issue after the change; `tests/test_retired_models.py` keeps the two retired ids out of the profile and routing.
