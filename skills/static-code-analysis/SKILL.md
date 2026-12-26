---
name: static-code-analysis
description: Run a static code analysis gate using lizard (cyclomatic complexity) and jscpd (duplication) on changed files. Used by code-reviewer as Stage 1 (lint/scan) and again as a precheck before Stage 2 review.
---

## Quick reference

- **Run:** `python "$HOME/.config/opencode/scripts/static-analysis.py" <changed paths>` (lizard + jscpd, nothing written into the repo)
- **PARTIAL** means duplication was not analyzed (inputs below the minimum block size): report it as not analyzed, never as a pass
- **Thresholds:** CCN ≤ 10 per function, duplication ≤ 10%, changed-line coverage ≥ 90% by default (`coverage.minChangedLines` in `.ai-framework.json` sets it per repository; `0` means no minimum)
- **Scope:** enforce only on changed lines — legacy violations are context, not blockers
- **Missing tool:** stop and report install command (`pip install lizard` / `npm install -g jscpd`)
- **For code-reviewer:** run as precheck before reading any code — reject immediately if fails
# Static Code Analysis

## Purpose

Run a lightweight, objective quality gate on changed files before human review begins. Enforces cyclomatic complexity and duplication thresholds. Scoped to the current change set — legacy violations outside the diff are recorded as context, not blocking.

---

## Thresholds (authoritative — do not restate elsewhere)

| Metric | Threshold |
|---|---|
| Cyclomatic complexity per function | max `10` |
| Duplication in changed lines | max `10%` |
| Changed-line test coverage | min `90%` by default; the repository's `.ai-framework.json` may set `coverage.minChangedLines` (a whole number from 0 to 100, where `0` means no minimum) |

---

## Prerequisites

Install once, globally:

```bash
pip install lizard
npm install -g jscpd
```

If either tool is missing when the command runs, **stop immediately** and report:

```
STATIC ANALYSIS — ENVIRONMENT PREREQUISITE FAILURE
Missing: [lizard | jscpd]
Install with: [pip install lizard | npm install -g jscpd]
Do not proceed until the tool is installed.
```

Do not treat a missing tool as a code failure. It is an environment issue the developer must resolve.

---

## How to run

Run the script on the changed files or folders. It runs lizard as `python -m lizard` (so PATH does not matter) and jscpd with the console reporter, and it writes nothing into the project. Only findings on lines the branch changed (against `diffBaseBranch`, else `origin/HEAD`) fail it; `CONTEXT:` lines are older findings. `SCOPE: whole files` means no base was found; `--all` asks for that:

```bash
python "$HOME/.config/opencode/scripts/static-analysis.py" <changed-file-or-dir> [...]
```

Read the `STATUS:` line and the exit code, not your own impression of the output:

| STATUS | Exit | Meaning |
|---|---|---|
| OK | 0 | both checks ran and passed |
| PARTIAL | 0 | complexity passed; duplication was not analyzed because the inputs are below the minimum block size. Say "duplication not analyzed", never "duplication passed" |
| FAIL | 1 | a threshold failed; `WARNING:` lines give function locations, `DUP_PERCENT:` the duplication |
| ERROR | 3 | a tool is missing or broke; the `INSTALL:` line gives the command |
| NOT_APPLICABLE | 0 | no supported source files in the given paths |

Do not run `lizard` or `jscpd` directly. A jscpd report folder inside the project gets staged and committed by mistake.

---

## Scope policy

Run whole-file tools, but enforce thresholds only for findings that intersect the **current change set** (the diff).

- **Complexity fails** only when an over-threshold function was introduced or modified by the current diff.
- **Duplication fails** only when duplicated blocks intersect changed lines and the duplication was introduced by the current change.
- **Coverage fails** only when changed-line coverage is below the configured minimum (see the table above; equal to the minimum passes).
- Existing legacy violations outside changed lines → **record as context**, not blockers. Do not expand task scope.

---

## Gate semantics

| Outcome | Result |
|---|---|
| Tool missing | PREREQUISITE FAILURE — stop, report install command |
| Threshold failure in current diff | BLOCKING — reject before reading any code |
| Threshold failure outside current diff | NON-BLOCKING — record as legacy context |
| Duplication not analyzed (STATUS: PARTIAL) | Record as unavailable, continue; never report it as a pass |
| Coverage infrastructure missing | Record as unavailable, continue |
| Coverage below threshold on changed lines | BLOCKING |
| All checks pass | Proceed to code review |

---

## Usage by agent

**`@code-reviewer`:** Runs static analysis as step 3 of its Stage 1 lint/scan run order (after formatter and linter, before SonarQube and Xray). Reports results in the lint report.

**`@code-reviewer`:** Runs static analysis as a **precheck before reading any code**. If static analysis fails or cannot run on the changed paths, issue an immediate rejection without reading the implementation. Do not inspect implementation details until this check passes.

```
REVIEW — REJECTED
[STATIC ANALYSIS] Static analysis failed or could not run — review stopped before reading code
```

**Coverage precheck:** After static analysis passes, check changed-line coverage if the repo has coverage infrastructure wired. If coverage is below the minimum from this skill's threshold table, reject immediately. A minimum of `0` turns the precheck off: skip it and report coverage as UNAVAILABLE (no minimum configured).

```
REVIEW — REJECTED
[COVERAGE] Changed-line coverage below the minimum (<N>%) — review stopped before reading code
```
