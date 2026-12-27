# ai-framework improvement plan (follow-on to the transition plan)

Status: proposed 2026-12-18 (decision #26, DEC-036). It starts after step 4.5 of `docs/archive/transition-plan.md` records its verdict in DEC-015 and step 4.6 tags 2.0.0.

Source: a read of ai-framework v1.9.0 against four repositories: `td-agentcraft-kit` (agentcraft), `software-factory-workshop-solutions` (workshop), `super-simple-software-factory` (SSSF) and `moshe-ai-developer-toolkit` (Moshe). Ideas that repeat a step of the transition plan were moved into that step (section 2). Only what remains is here.

## 1. Rules

- **Start condition.** Nothing in section 3 changes a framework file before the 4.5 verdict and the 2.0.0 tag. The soak measures `agents/`, `skills/`, `commands/`, `scripts/`, `AGENTS.md`, `opencode.json` and `execution/`, so they stay frozen.
- **Allowed before the start:** the read-only checks (section 6), decisions written as `proposed`, and new files that nothing calls yet (pilots, with tests).
- **Decisions before changes.** Every item gets a DEC first, written in one batch (as S.2 to S.5 did). DEC numbers are assigned when the batch merges.
- **Three PRs per item:** add the new piece unwired, wire it in, remove the old one. Only the last two change existing files. A PR stays under 400 changed lines, and deleted lines count, so split removals by file.
- **Who edits what.** Live files are edited by hand, or by a plain assistant in the worktree `../ai-framework-new`, not through `/task` (pilot runbook). `/task` is for the additive new-file pilots only.
- **One branch at a time.** Run `git merge main` before each PR. Add the `CHANGELOG.md` line last. Hotspot files: `CHANGELOG.md`, `README.md`, `agents/orchestrator.md`, `AGENTS.md`, `execution/policy.json`, `execution/profiles/default.json`.
- **Green after every PR:** `python tools/validate_framework.py`, `python tools/generate_routing.py --check`, `python setup.py --verify`, `python -m unittest`. When `agents/code-reviewer.md` or `agents/qa.md` changes, re-run `tests/bench` as well: the reviewer is the benchmark baseline.
- **Prose and tests together.** Wording-guard tests change in the same PR as the prose they pin.
- **Versions.** The additive wave ships as 2.1.0. Removing an agent, skill or command is a major bump (step 4.6), so waves 2 and 3 ship together as 3.0.0.
- **Section 10 of the transition plan** ("What is not changing") lists folders only Phase S may change. When this plan starts, a DEC adds this plan to that sentence.

## 2. Already in the transition plan

These are not items here. The transition plan was amended (decision #26) so the work happens inside its own steps.

| Idea | Where it lives | What was added |
|---|---|---|
| Baseline against bare model and `/quick` | Step 4.5 (soak) | Record agent hops, review-fix cycles, cost, tokens and responses per PR (Rule 14 count). Optionally repeat 2-3 soak tickets as `/quick` or as a bare model in a clean clone. Framework files stay frozen during the soak |
| Decide whether the gatekeeper tier can drop | Steps 3A.4 and 4.5 | The verdict is the evidence for item 1 below |
| Protected paths enforced in code (SSSF `protected_files`) | Step 3A.2 (`protected_paths` check) and 3C.1 (deferred runner write gate) | Nothing new. See "Optional" in section 3 |
| Docs archive and README rewrite | Steps 5.1, 5.2 and 5.4 | Item 11 below follows them. The "always kept" list of 5.2 is amended there |

## 3. Items, ranked from most to least effective

"Effective" means the reduction in cost, latency or failure risk per task, relative to effort and risk. It is a judgment. The 4.5 soak data may re-rank it.

| # | Item | Wave | Depends on | Size |
|---|---|---|---|---|
| 1 | Remove the gatekeeper hop | 2 | 4.5 verdict, items 2 and 6 | Medium |
| 2 | Finding IDs and a retry cap | 1 | none | Small |
| 3 | Diff-scoped static analysis | 1 | none | Medium |
| 4 | Lane procedures out of `orchestrator.md` | 2 | none | Medium |
| 5 | Conditional `plan-reviewer` | 2 | step 3B.2 | Medium |
| 6 | Reviewer scope pass | 1 | none | Small |
| 7 | Java/Spring pack and Java naming rules | 1 | none | Medium |
| 8 | Intake brief: explicit vs undecided | 1 | none | Small |
| 9 | Fold `refactor-planner` into `architect` | 2 | none | Small |
| 10 | One session per PR | 2 | soak data on Rule 14 | Small |
| 11 | Merge the skill surface and consolidate docs | 3 | steps 5.1, 5.2 | Medium |
| 12 | Deliberate-fault check in `tdd` | 1 | none | Tiny |

Evidence behind the ranking: Moshe's workshop (7 spikes on Spring apps) found full correctness for one-shot and process runs alike (40 of 40 in the last two spikes) at 2.0 to 4.4 times the cost for process. The real differences were qualitative (tests added, duplicate paths consolidated, latent bugs found, decisions recorded). Their process arm was one agent, so a seven-hop pipeline likely costs at least as much (inference). Caveats: one model class, tickets that named their touchpoints, 5 runs per cell.

### 1. Remove the gatekeeper hop

**Effect.** One fewer agent session on every task, `/quick` included. Most of the checklist relays other agents' results; the rest is judgment and memory.

**Condition.** Only if the 4.5 soak shows that the gatekeeper's judgment items caught nothing that the code review, QA and the gate checks had not already caught. If it is unclear, keep the gatekeeper and drop this item.

**Independence.** `policy.json` has two edges with the gatekeeper as validator (`code-reviewer` and `qa`, both different-family). Removing the agent removes both. The DEC must say who checks the reviewer and QA instead: `gate-check.py` validates their reports against the diff (findings point at lines in the diff; the verdict matches the severities; the QA report covers the changed files), and the reviewer benchmark (`tests/bench`, E12/E17) is the reliability evidence.

**Change**
1. Add `scripts/gate-check.py`: read the review and QA reports (`execution/schemas/`), the branch name and the diff; print `STATUS: OK` or `STATUS: FAIL` with `REASON:` lines, as `quick-lane-check.py` does.
2. Move the atomicity and spec-compliance judgment into `code-reviewer` (item 6). Move the memory-update proposal (`.ai-framework/project-overview/sub/*.md`) into the orchestrator's handoff step.
3. Rewire: `agents/orchestrator.md` (the gatekeeper step), `AGENTS.md`, `commands/task.md`, `commands/review.md`, `instructions/AGENTS-reference.md`, `README.md`, `workflow-guide.md`, and the skills that name the gatekeeper (`agent-guidelines`, `atomic-changes`, `caveman`, `documentation`, `handoff`, `third-party-policy`).
4. Remove `agents/gatekeeper.md`, the two policy edges, the profile entry, then run `python tools/generate_routing.py` and commit `execution/routing.json`.
5. Replace or delete `tests/test_gatekeeper_scope.py`; update `tests/test_test_runner_allow.py`, `tests/test_quick_lane_wording.py` (it asserts the gatekeeper knows `Lane: quick`) and `tests/test_agent_set.py`.

**PRs.** (a) `gate-check.py` and tests, unwired. (b) item 6 merged. (c) rewire the text and orchestrator. (d) remove the agent, edges, profile, routing and tests, split by file.

**Done when.** `/task` and `/quick` finish with no gatekeeper session; a seeded bad report makes `gate-check.py` block; the green checks pass.

**Risk.** One LLM layer and two independence edges go away. Mitigation: the soak evidence, `gate-check.py`, and the benchmark.

### 2. Finding IDs and a retry cap

**Effect.** Stops runaway review loops and makes rework traceable. `review-report.schema.json` has severity, category, message, file and line, but no `id`, `status` or closure evidence, and no cap on the review-fix-review loop was found in the orchestrator, reviewer, QA or `agent-guidelines` (confirm with check 2, section 6). agentcraft stops and reports instead of cycling; SSSF caps fix loops at 3.

**Change**
1. Add optional `id` (stable per change, for example `F-001`), `status` (`open` or `closed`) and `closed_by` to `execution/schemas/review-report.schema.json` and `qa-report.schema.json`; update `execution/runner/contract.py` and `tests/test_contract.py`.
2. `agents/code-reviewer.md` and `agents/qa.md`: keep IDs across passes, never renumber, and reopen a closed finding only with new evidence.
3. `agents/orchestrator.md`: after the configured number of failed cycles on one finding, stop and ask the developer. Key `reviewCycles` in `.ai-framework.json`, default 2, read where `maxDiffLines` is read.
4. After the agents emit IDs, make `id` and `status` required.

**PRs.** (a) optional schema fields. (b) agent and orchestrator text, config key. (c) required fields.

**Done when.** A seeded failing finding stops the flow after the configured cycles and asks the developer.

**Risk.** A cap of 2 may stop a legitimate multi-step fix. Tune it with soak data.

### 3. Diff-scoped static analysis

**Effect.** A legacy finding in a touched file no longer blocks an unrelated PR. agentcraft enforces thresholds only on findings that intersect the diff.

**Change**
1. `scripts/static-analysis.py` (from what was read, it takes paths, not changed lines; check 1): add a base ref, defaulting to the same base the diff-size check uses (`diffBaseBranch`, else `origin/HEAD`). Run `lizard` and `jscpd` on whole files, keep findings whose line ranges intersect `git diff -U0`, and fall back to whole-file for renamed files and say so.
2. Keep every threshold in one config. Do not repeat the numbers in skills or agent files.
3. Add an isolated ESLint ruleset for JS/TS that never reads or edits the project's ESLint config: functions of at most 20 non-blank lines, at most 3 parameters, no boolean literals as call arguments, with a refactoring hint per violation.
4. Update `skills/static-code-analysis/SKILL.md` and Stage 1 of `agents/code-reviewer.md`. Add tests next to `tests/test_diff_size_check.py`.
5. Lizard rule (step 5.3b): a PR that touches `scripts/static-analysis.py` adds no new or higher warning. Fix its over-limit functions first, in the same PR or one before.

**Done when.** A PR touching a file that holds an old over-threshold function passes; a PR that adds one fails.

### 4. Lane procedures out of `orchestrator.md`

**Effect.** Every orchestrator session carries the `/review`, `/quick` and `/oversize` procedures even when none runs. `orchestrator.md` is about 22 KB (about 5.5k tokens, estimated as characters divided by 4). Measure the lane share before you start.

**Change**
1. Move the lane sections into `commands/review.md`, `commands/quick.md` and `commands/oversize.md`; leave a one-line pointer for each in `orchestrator.md`.
2. Keep in `orchestrator.md`: tool preference, delegation rules, load lists, Steps 1-10.
3. Update `tests/test_quick_lane_wording.py` and `tests/test_first_run_gate_wording.py` to read the new files. Check that the headless runner still delivers the command text to the orchestrator.

**Done when.** `orchestrator.md` is at most about 60% of its size and the lane tests pass.

**Risk.** Logic spreads over more files. The pointers and the tests contain it.

### 5. Conditional `plan-reviewer`

**Effect.** The review (Claude, Opus-class) runs on every HLD today. On a one-PR design it adds cost and little independent value, because the code review and QA still follow. DEC-015 and DEC-017 say code, not an agent's judgment, decides process.

**Depends on** step 3B.2 (the same role moves into the runner).

**Change.** A script decides: run `plan-reviewer` when the PR table has more than one row, or the HLD declares a contract, database, security or dependency change (a structured field the architect fills in); a developer request always runs it. Find the places that make the review mandatory with `git grep -n plan-reviewer AGENTS.md agents/orchestrator.md README.md`. Add trigger tests.

**Done when.** A one-row HLD with no flagged area skips the review; a two-row HLD runs it.

**Risk.** A weaker independent check on small designs. Re-check with soak data.

### 6. Reviewer scope pass

**Effect.** `code-reviewer` has one line on this ("no unnecessary complexity"). agentcraft's Reviser treats unnecessary size as a scope finding; the workshop's review checks the code against each decision's consequences. This is a stage in the existing agent, not a new one.

**Change**
1. Add a scope stage to `agents/code-reviewer.md`: does the diff match the PR row and the spec; is every new file, layer, abstraction, configuration seam and test justified by a distinct responsibility, a required boundary, shown reuse or required behavior; is the PR one concern. Concrete complexity that hides behavior or adds maintenance without need may block; a taste preference is non-blocking.
2. `agents/architect.md`: one "must not happen" line per design decision in the HLD. The reviewer checks each one and cites the file and line.
3. Keep the file size flat: move tool-running stages into scripts when adding this.

**Done when.** A seeded over-engineered diff (an interface with one implementation, an extra configuration seam) and a diff that violates a recorded consequence are both flagged with file and line, and `tests/bench` shows no regression.

### 7. Java/Spring pack and Java naming rules

**Effect.** The framework is stack-agnostic and learns patterns in first-run, but has no Spring correctness guidance: Boot 3 against 4 test packages, Jackson 2 and 3, validation through proxies, transaction boundaries, and the split between declared, implemented, tested and executed.

**Change**
1. Create `skills/java-spring/` from Moshe's `skills/backend-dev-guidelines/` (`skill.md` and `resources/`). Keep the discover-before-design table, the vertical-slice section and the task-to-resource table. Cut GraphQL, Lombok and other project-specific material.
2. Load it only when `.ai-framework/project-overview/stack.md` shows Java (`pom.xml` or `build.gradle`), from `backend`, `code-reviewer` and `qa`. Add it to `skill-rules.json`, the agent load lists and the README skill list and count.
3. Add the Java naming rules from Moshe's `instructions/SHARED.md` to `skills/clean-code-naming`: named predicates for domain conditions, one abstraction level per method, the four-question self-check.
4. A TS/React pack, if wanted, is written from your own conventions. Moshe's frontend skill is tied to Apollo, Redux and Cesium.

**Done when.** A Spring task loads the pack; a non-Java task does not.

### 8. Intake brief: explicit vs undecided

**Effect.** The workshop's `intake` compresses an issue into the problem, what is explicit and what is undecided. When a work item already carries acceptance criteria (Rule 15 reads Azure DevOps items through `scripts/provider-access.py workitem`), a full grill repeats the ticket.

**Change.** In `agents/product-manager.md` and `skills/grill-me`: given a work item or ticket, write the three-part brief first, show it for confirmation, then grill only the undecided list. The brief must list at least one undecided item. Keep the necessity check.

**Done when.** A well-specified ticket gets a few questions; a vague one still gets the full grill.

### 9. Fold `refactor-planner` into `architect`

**Effect.** One fewer agent. `refactor-planner` is human-triggered and uses the same model as `architect` (`gpt-6.1-sol`, DEC-034), and both produce plans.

**Change.** Add a refactor mode to `agents/architect.md` (measured baseline, incremental steps, no code until confirmed). Route refactor tasks to `@architect` in `agents/orchestrator.md`. Delete `agents/refactor-planner.md`; update `execution/policy.json`, `execution/profiles/default.json`, `execution/routing.json` (regenerate), the README, `skills/improve-codebase-architecture` and the tests (`git grep -n refactor-planner` lists them). `plan-reviewer` independence still holds.

**Done when.** "Plan a refactor of X" runs in `architect` with the output format it had.

### 10. One session per PR

**Effect.** Rule 14 switches to compressed output and writes a handoff after more than 8 agent responses, and a regular PR is 7 agent responses before any rework (by count). A PR is a natural boundary, with its state on disk (branch, PR table). DEC-032 already lets `caveman` and `handoff` load by themselves.

**Change.** At Step 10 of the orchestrator, after the PR is opened and more PRs remain, suggest a new session with `/handoff`. Make `caveman` developer-invoked only and drop or raise the automatic trigger. Update `AGENTS.md` Rule 14 and the tests that name it. Decide with the 4.5 data on how often Rule 14 fires.

**Done when.** A multi-PR task stays readable with no automatic mode switch inside a PR.

### 11. Merge the skill surface and consolidate docs

**Effect.** Mostly maintenance, not tokens: an unused skill costs only its short description.

**Change** (a new DEC supersedes the "clean-code skills stay" part of DEC-028; each merge is its own PR)
1. Move the 8 `clean-code-*` skills under `skills/code-standards/references/`. `code-standards` already routes to them, so loading stays selective.
2. Merge `static-code-analysis`, `linting-tools`, `xray-scanning` and `crap-score` into one `quality-gates` skill with references. Keep `build-verify` separate (seven agents load it).
3. Make `repo-topology`, `localization` and `git-hooks` references of `first-run-analysis`, with a path pointer for later tasks.
4. Delete `skills/surgical-changes` after `git grep` confirms that only `agents/frontend-error-fixer.md` loads it (Rule 10 already states it).
5. Delete `instructions/AGENTS-reference.md` (the README and `orchestrator.md` carry its content).
6. With steps 5.1 and 5.2: archive `docs/archive/transition-plan.md`, `inventory.md`, `parity-draft.md`, `pilot-runbook.md`, `session-summary.md` and `framework-audit-2026-11.md` to `docs/archive/`; keep `docs/decisions/`. `tests/test_release_gate_text.py` and `tests/test_quick_lane_wording.py` read `docs/archive/transition-plan.md`, so change them in the same PR. This plan is archived last.
7. Write the README once (step 5.4) after waves 2 and 3, against the final agent and skill lists.

Result: about 43 skills become about 28. Together with items 1 and 9, 15 agents become 13.

### 12. Deliberate-fault check in `tdd`

**Change.** Add 4-6 lines to `skills/tdd/SKILL.md`, limited to consequential behavior: break the code on purpose, watch the test fail, restore it and re-run. Add the red-first rule for bug fixes. `qa` reports the fault and the result for those tests. This replaces the deleted `mutation-testing` skill without a tool and costs a little LLM time, so keep it to one or two tests per PR.

### Optional

- **`notify`** (agentcraft): a message when an unattended run ends. Rule 12 forbids outbound calls, so it needs the same documented exception as the provider scripts. Only if you run long unattended sessions.
- **`web-research-specialist` as optional:** human-triggered, and Rule 12 blocks external access by default. Needs setup support for optional packs.
- **Config-change trailer** (pre-push variant of `protected_paths` for `.ai-framework.json` and hook changes, in the style of `Dependency-Approved:`): only if step 3C.1 stays deferred past 2.0.0.
- **Gemini family** (decision #27 of the transition plan, DEC-037): the last item of both plans, not part of any gate. When a provider offers a Gemini model, add it to `execution/policy.json` as an experimental model, run the reviewer and `qa` benchmarks with it as a candidate and record the evaluation. Until then nothing waits for it.

## 4. Waves

| Wave | Items | Release |
|---|---|---|
| 1 (additive) | 2, 3, 6, 12, 8, 7 | 2.1.0 |
| 2 (cuts) | 1 (if the 4.5 verdict allows), 5, 9, 4, 10 | 3.0.0 with wave 3 |
| 3 (consolidation) | 11, then the README rewrite (5.4) | 3.0.0 |

Items 2 and 6 come before item 1 because the gatekeeper's work moves into them.

## 5. Status tracker (update as you go)

| # | Item | DEC | Branch | PR | Status |
|---|---|---|---|---|---|
| 1 | Remove the gatekeeper hop | | | | dropped: the soak kept the gatekeeper (one real catch, one miss), DEC-052 |
| 2 | Finding IDs and a retry cap | DEC-052 | | | done except making `id` and `status` required, after real runs |
| 3 | Diff-scoped static analysis | DEC-053 | | | built, without the ESLint ruleset |
| 4 | Lane procedures out of `orchestrator.md` | DEC-055 | | | built; orchestrator.md is about three quarters of its size, not the 60% aimed at |
| 5 | Conditional `plan-reviewer` |  | | | deferred with step 3B.2 (DEC-051) |
| 6 | Reviewer scope pass | DEC-052 | | | built; seeded over-engineered diff not yet tried |
| 7 | Java/Spring pack and naming rules |  | | | dropped: the framework stays language-agnostic |
| 8 | Intake brief | DEC-052 | | | built |
| 9 | Fold `refactor-planner` | DEC-054 | | | built |
| 10 | One session per PR | DEC-055 | | | built |
| 11 | Skill surface and docs consolidation |  | | | done as far as wanted (DEC-049, DEC-050) |
| 12 | Deliberate-fault check | DEC-052 | | | built |
| 13 | Gemini family (optional extension) | | | | not started |

## 6. Read-only checks before the first DEC

Run these in the repository (Git Bash). Each one fixes an assumption this plan makes.

1. `python scripts/static-analysis.py --help`, then read `main`. Does it scope findings to changed lines? (item 3)
2. `git grep -n -i -E "reviewCycles|max.*(cycle|loop|attempt)" agents AGENTS.md skills` finds no retry cap? (item 2)
3. Read `agents/code-reviewer.md` in full: its stages and size (items 1, 3, 6).
4. From the soak run records (`execution/runner/runs/`) and your sessions: agent responses per PR against the Rule 14 limit of 8 (item 10).
5. `git grep -n "surgical-changes" agents skills AGENTS.md README.md` shows the loaders (item 11).
6. Read sections 2, 7, 8 and 9 of `docs/archive/transition-plan.md` for constraints on any item before its DEC.
7. Check the status of step 4.5 (how many soak PRs are done) and DEC-015.
8. `lizard scripts/static-analysis.py` for the current complexity of `main` (item 3).

## 7. Not adopted

- agentcraft's mandatory Builder, two Revisers and Refactorer in fresh sessions on every change (more hops than the pipeline), "leave code a little better" (contradicts Rule 10), a blanket no-comments rule (wrong for public Java APIs), and the `.agent-craft-work` state machine.
- SSSF's Python-controlled pipeline and SQLite trace UI (a rewrite; the headless runner already goes that way), and the workshop's repo-root `brief.md`, `plan.md` and `review.md`.
- Moshe's IDE-MCP navigation (Rule 11; the code graph covers it), `master-hld-generator`, `teach`, `mapping-project-overview`, the Sentry, Apollo, Redux and Cesium skills, and "do not commit unless asked" (the opposite of Check 4, by design).

## 8. Resume here (handoff)

**State on 2026-12-26.** 2.0.0 is tagged with the verdict "keep". The transition plan is finished and archived; step 3B.2 is deferred (DEC-051). Item 11 steps 1, 4, 5 and 6 are done; steps 2 and 3 were skipped by the developer's choice.

**Order, one PR each:** (1) done, DEC-052; (2) item 3, DEC-053; (3) items 4, 9 and 10; (4) project skills and docs, in place of item 7.

**PR 4, agreed with the developer on 2026-12-27**
- First-run lists each repo's own skills and docs in `stack.md`, with when to read each. Agents read them by path, also from a parent folder: OpenCode finds project skills only from the session folder upwards.
- On a conflict the project wins on code style, patterns and architecture; the framework wins on safety (permissions, git, secrets).
- `[XXX]` and its checks are removed. First-run writes `stack.md` last, so a missing or empty one means first-run is due.

**Left over from the transition plan, none of it blocking**
- A fresh-clone install that follows only the README (5.4).
- Check the `tools/usage.py` table against a known run (5.5).
- Claude Code, Codex and Gemini entry points are untested: none is installed (4.7).
