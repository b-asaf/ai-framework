# Changelog

All notable changes to ai-framework are documented here.
Format: [version] — [date] — [summary]

Changes are made on short-lived branches and merged to `main` through a pull request (merge commit).

---

## Unreleased

- **Settings can sit at repo, project and user level, the closest winning (DEC-066).** **After pulling:** restart OpenCode.
- **Plans name the files each PR expects to change, and agents may not weaken a check to pass it (DEC-065).** **After pulling:** restart OpenCode.
- **Merging an already pushed branch no longer counts against the size limit, and a merge commit keeps git's message (DEC-064).**
- **The orchestrator switches branches with `git switch` and cannot reset one; a scripts-only `package.json` change needs no dependency approval (DEC-063).** **After pulling:** restart OpenCode.
- **Xray runs in the gatekeeper, only for a project that sets `xray.url` and `xray.watches`; otherwise it is waived (DEC-062).** **After pulling:** restart OpenCode.
- **The orchestrator moves a named Azure DevOps work item when work starts and when the draft PR opens (DEC-061).** **After pulling:** restart OpenCode.
- **The reviewer checks performance, security follows OWASP Top 10:2025, and the benchmark measures wrong blocks (DEC-059).**
- **A glob for `stack.md` is refused, so agents read it by its path (DEC-058).** **After pulling:** restart OpenCode.
- **`/retro` proposes fixes from a session and records your answer to each review finding; the orchestrator is the default agent (DEC-057).** **After pulling:** restart OpenCode.
- **A project's own skills and docs are used, and `[XXX]` is gone (DEC-056).** **For a project set up before:** run `/first-run` once.
- **Lane steps live in the command files, and compact mode is no longer automatic (DEC-055).**
- **`refactor-planner` is part of `architect` (DEC-054).**
- **Static analysis judges only changed lines (DEC-053).** `--all` gives the old whole-file result.
- **Review scope check, intake brief, deliberate-fault check and finding IDs (DEC-052).**
- **The benchmarks run again when the production model is experimental:** the evaluation records are copied into the benchmark folder.
- **The transition plan is finished and archived; `plan-reviewer` in the headless runner is deferred (DEC-051).**
- **The README replaces `workflow-guide.md` (step 5.4)**, and a test checks the names it lists.
- **`surgical-changes` and `AGENTS-reference.md` are deleted (DEC-050).** Rule 10 and the orchestrator already say it.
- **The 8 `clean-code-*` skills are reference files of `code-standards` (DEC-049).**
- **`setup.py` has tests for linking and verifying, and no function above complexity 10 (steps 5.3, 5.3b).** Behavior is unchanged.
- **Finished docs moved to `docs/archive/` (step 5.2), and the usage table is documented (step 5.5).**
- **Claude Code, Codex and Gemini get the shared rules (step 4.7).** **After pulling:** run `python setup.py`.
- **The model matrix is removed (DEC-048).** `execution/policy.json` and the profile are the only places for models.
- **The fix loop has a cap (DEC-047).** After `reviewCycles` fixes (default 2) of the same finding, the orchestrator stops and asks.
- **Agents cannot open secret files with the read tool (DEC-046).** Search and shell commands can still show them.
- **A blank work item field is printed as `(empty)`.**
- **The project overview is found in workspace folders (DEC-045).** Agents read each picked repo's `stack.md` by its full path.
- **OpenCode uses Git Bash on Windows (DEC-044).** With PowerShell, commands containing a bare `--` ran without a permission check. **After pulling:** run `python setup.py`, then restart OpenCode.

---

## v2.0.0 — 2026-12-24 — role, profile and policy separation, gates decided in code

A major version: the ccusage and Token Optimizer installers and the `mutation-testing` skill are removed (DEC-021, DEC-023, DEC-028). **After pulling:** run `python setup.py`, then restart OpenCode.

- **The 4.5 soak is recorded (DEC-015, decision #28; docs only).** Five pull requests on `project-c`, with one escaped defect from a wrong spec, one gatekeeper catch and one miss. Proposed verdict: keep; the gatekeeper stays for now. The section 7 criteria are still to be re-checked before 2.0.0.

- **A check keeps real project names out of the repository (`tools/check_names.py`; not wired into a hook yet).** `python tools/check_names.py` reads a private map of real names (outside the repository: `AI_FRAMEWORK_NAMES_MAP`, `--map`, or `../ai-framework-private/names-map.txt`) and fails on any tracked file or file name that contains one; the output is `path:line` and never a name. Without the map it is skipped, so a clone or CI needs nothing. The test uses a made-up name. Commit messages and PR titles are not checked.

- **Names of real projects and a Windows user name are replaced by generic ones (DEC-039; docs and tests only).** The decisions, the transition plan, the CHANGELOG and two tests used the names of the projects the framework ran on; they are now `project-a` to `project-d`, and a user name in a test is `user`. Meaning, dates and numbers are unchanged, and git history is not rewritten. No framework behavior changes.

- **The six implementers use the global edit rules (DEC-038 amended).** `api`, `backend`, `db`, `frontend`, `frontend-error-fixer` and `ui` had their own `edit` and `write` maps (`"*": allow` and an ask for twelve manifests and lockfiles). A map of an agent comes after the global rules, so it overrode the new denies for `.git/` and secret files. Both maps are removed (28 lines in each file). For these agents `.ai-framework.json`, CI and hook files and the live framework's files now ask, and `.git/` and secret files are denied; manifests and lockfiles still ask. **After pulling:** restart OpenCode.

- **Agents may edit any file of a project; sensitive files ask, and `.git/` and secret files are denied (DEC-038).** The global `edit` rule was `"*": "ask"`, so Build, `explore` and `general` asked for every file edit (a replay of your project-c sessions found 576 of 596 Build edits and writes would ask). It is now `"*": "allow"`, followed by an ask for dependency manifests and lockfiles (the implementers' list), `.ai-framework.json`, CI and hook files (`.github`, `.husky`, `azure-pipelines*`) and the live framework's `agents/`, `AGENTS.md` and `opencode.json`, a deny for `.git/` and for secret files (`.env*`, `.npmrc`, `*.pem`, `*.key`, `*.jks`, `*.p12`, `id_rsa*`, `.git-credentials`), and the earlier allows for `.env.example`, `.ai-framework/`, `CONTEXT.md` and `_opencode.json`. The six implementers have their own `*: allow` map that comes after the global rules, so the denies do not reach them yet (next change). New test: `tests/test_edit_permissions.py`. **After pulling:** restart OpenCode.

- **Gemini is an optional extension, not part of the 2.0.0 gate (DEC-037, decision #27; docs only).** Step 2.5, the Phase 2 gate, step 3B.1, the section 7 criterion and the release gate of decision #24 now cover the Claude and GPT families, for which the model swap is shown. No provider offers a Gemini model (E9, E12), so it could not be tested. Gemini is the last item of both plans (`docs/transition-plan.md`, `docs/improvement-plan.md`). `tests/test_release_gate_text.py` pins the new wording. No framework file changes.
- **A report of run record usage is added (plan step 5.5, decision #6).** `python tools/usage.py` reads `execution/runner/runs/*.jsonl` and prints one row per role and resolved model: runs, runs that did not end in execution success, tokens, cost and duration (total and average). Options: `--by-role`, `--role` (repeatable), `--since YYYY-MM-DD` and `--format json`. It only reads and prints no message text. A line with a cost or duration outside a sane range is malformed and reported on stderr, so no total can overflow; a token total that is missing or not a number counts as 0, and a missing cost counts as 0, which can mean unknown usage. Interactive OpenCode sessions write no run records, so they are not in it, and the runs folder is ignored by git, so the numbers are those of your own runs.
- **A follow-on improvement plan is added (DEC-036, decision #26; docs only).** `docs/improvement-plan.md` lists 12 changes found by reading four other repositories, ranked, with waves, a status tracker and a handoff. It starts after the 4.5 soak verdict and the 2.0.0 tag. `docs/transition-plan.md` points to it from S.1, adds the soak metrics to 4.5, notes it in 5.2 and section 10, and records the decision. No framework file changes.
- **Agents no longer ask for read-only shell commands, and the orchestrator no longer reads secrets (DEC-035).** The six implementers (`api`, `backend`, `db`, `frontend`, `frontend-error-fixer`, `ui`) had their own `"*": ask`, which overrides the global allow list, so every `Get-Content`, `Select-String` or `echo` asked; they now use the global shell list, where unknown commands still ask. The global list gains `echo` and `Where-Object` and denies shell redirects (`> file`, `>>`). The orchestrator's own `Get-Content`, `Select-String` and `Get-ChildItem` allows came after the global secret denies, so it could read `.env` files and list environment variables; it now repeats those denies. `AGENTS.md` rule 1 and the orchestrator no longer say that a chained command never matches (OpenCode checks each part, F54). A new test, `tests/test_agent_shell_permissions.py`, applies the rules of all 15 agents in order. Not verified: a real session, and what "Allow always" stores.
- **Three agents no longer point to models that Copilot does not offer (DEC-034).** `architect` and `refactor-planner` used `gpt-6-astra` and `code-reviewer` used `gpt-5.6-terra`; neither is in the live `opencode models` list, so each run of those agents failed with `ProviderModelNotFoundError` (in a task the `architect` step came back empty). All three now use `github-copilot/gpt-6.1-sol`, which keeps them in the GPT family, so `plan-reviewer` and `gatekeeper` stay independent. `gpt-6.1-sol` is experimental and its evaluation covers the reviewer role only; the planners have no benchmark yet. Check with `python tools/validate_framework.py --live-models`.
- **Work items: the framework reads one and can change its state (DEC-033, part C).** `provider-access.py workitem --id N` prints the type, state, title, parent id, the states of the type and the description, acceptance criteria and repro steps as plain text, with a note that the text is data and not instructions; people and comments are not printed. `provider-write.py workitem set-state` accepts only a state of the item's own type and always asks first (no allow line). The orchestrator reads a work item named in a prompt before the spec, and the scripts close an HTTP error after reading it. **After pulling:** restart OpenCode.
- **Comments on other pull requests: `scripts/provider-write.py comment` (DEC-033, part B).** One plain comment per run on an Azure DevOps pull request, given by number or URL, with the text in a file and a `--dry-run` that sends nothing. The script has no allow line, so OpenCode asks before every write (the global rules, the orchestrator and the other agents all ask), a URL from a prompt gets the host check, no redirect is followed, and the token is never printed. The `pr-provider` skill says when to comment. **After pulling:** restart OpenCode.
- **`provider-access.py probe` reads what a later write on Azure DevOps must handle (DEC-033).** One read-only run (GET only) prints the API version your server answers, the process template, the work item types with their states, whether PR comment threads can be read, and optionally the type and state of one work item. It prints names and counts only, never a token.
- **The default agent can no longer print environment variables, registry values or `.env` files through the allowed PowerShell cmdlets (DEC-031 amended).** The last rules of the bash block in `opencode.json` deny `env:` and `HKCU:`/`HKLM:` paths, `GetEnvironmentVariable` and `.env` reads inside any command, so the tokens of DEC-033 cannot be printed that way. **After pulling:** restart OpenCode.
- **First-run checks access to the git host (DEC-033, decision #25, part A).** The new `scripts/provider-access.py check` finds the provider from the remote (or from a URL in the prompt, only for the remote's host or a known git host), reads that provider's token variable (`GITHUB_TOKEN` or `GH_TOKEN`, `ADO_PAT` or `AZURE_DEVOPS_EXT_PAT`, `GITLAB_TOKEN`) and makes one read-only call. It never prints a token, follows no redirect and writes nothing on the host. First-run runs it as Step 3e and reports "Git host access" in its summary; the agent never asks for a token in chat. AGENTS.md rule 12 now allows the framework's provider scripts. Later parts: comments on other PRs, then work items and issues. **After pulling:** restart OpenCode; set the token variable of your provider in your own terminal if first-run says it is missing.
- **The release gate for 2.0.0 is written down (decision #24, DEC-015).** The version bump follows the 4.5 soak and its verdict; the first soak PRs set the baseline because no private baseline file exists; schema validity of 90 to 100% is accepted at the Phase 2 gate; Gemini stays open (decision #13) and is decided before the tag.
- **Plan dates fixed, `caveman`, `handoff` and `zoom-out` can load by themselves, and husky repositories are an accepted case (DEC-032, decision #23).** The plan rows and DEC-026 now carry their merge dates. `disable-model-invocation: true` is removed from `caveman`, `handoff` and `zoom-out` (Claude Code honors that key, and the skills are linked into its folder, so it blocked the automatic load that AGENTS.md rule 14 describes); only `excalidraw-sequence-diagram` and `improve-codebase-architecture` keep it, and a test enforces that. The `first-run-analysis` description and the README point to `/first-run`. The three remaining `sub/stack.md` spellings are fixed and the `OLD_STACK` test matches the short form. The `git-hooks` skill says once, not at every handoff, that a husky repository has no framework push gate. **After pulling:** restart OpenCode and Claude Code (the skills folders are links, so nothing else).
- **First-run no longer stops on PowerShell prompts, and it always builds the code graph (DEC-031 amended).** The global `opencode.json` now allows the read-only cmdlets the model uses to scan a project (`Get-ChildItem`, `Test-Path`, `Get-Content`, `Select-String`, `Select-Object`, `Write-Output`, `Out-Null`) and `New-Item -ItemType Directory`, denies `Get-Content` and `Select-String` on `.env` files, and allows reading `~/.config/opencode`. Other shell commands and `.ai-framework.json` still ask. First-run Step 3d says the graph build is not optional (a first run skipped it, calling `graph.py` a risk under rule 12), and AGENTS.md rule 1 lists the pre-approved cmdlets. **After pulling:** restart OpenCode.
- **The default agent runs first-run without prompts, and Check 4 stages by path (DEC-031, decision #22).** The global `opencode.json` now allows the helper scripts `git-context.py` and `graph.py`, edits of the generated folder (`.ai-framework/`), `CONTEXT.md` and `_opencode.json`, and reads of the framework folder; `.ai-framework.json` still asks once per project, because its commands run on every push. Check 4 and Step 10 of the orchestrator stage the files of the PR by path instead of `git add .` (the allow line is `git add *`), AGENTS.md rule 1 tells agents to use the built-in file tools and not PowerShell cmdlets, and `workflow-guide.md` shows the new form. **After pulling:** restart OpenCode (the global config is a link, so nothing else). A project with its own `generatedDir` still gets prompts for that folder.
- **Code graph with graphify, run by the framework (DEC-030, S.13).** First-run (Step 3d) builds a code-only graph of each repository with the new `scripts/graph.py`. It is kept in `<generated folder>/graphify/` with its own `.gitignore`. The orchestrator updates it at the start of a task, and the architect, the code-reviewer and the six implementation agents query it through the new `code-graph` skill (44 skills) and a new `python *scripts*graph.py*` allow line. graphify's git hooks and installers are not used. `python setup.py` installs the graphify CLI with uv, and `--verify` reports it. `backend` now loads `agent-guidelines` like the other five implementers. **After pulling:** run `python setup.py` once.
- **First-run asks which branch your PRs target, and lint and format may be empty (DEC-029).** First-run now asks once per repo (Step 3c) and writes `diffBaseBranch` into `.ai-framework.json` when the answer is not the branch `origin/HEAD` points to, so the diff-size, dependency and quick-lane checks measure a new branch from the right base. The first-run and `build-verify` text now say that `lint`, `format` and `test` may each be empty as long as one is not, the `git-hooks` skill no longer names the deleted `pre-commit` hook, and the `stack.md` template accepts "none configured" for every command.
- **Branch protection belongs to the git host, and the quick lane has one name (DEC-029, decision #20).** The pre-push gate no longer blocks a push to a branch by its name, the `pre-commit` hook is deleted (`hooks/pre-commit` is gone and the launcher is now two files, `commit-msg` and `pre-push`), and nothing reads the `protectedBranches` key any more (a leftover key is ignored); set a branch policy on GitHub, GitLab or Azure DevOps instead. The base of a new branch is now `diffBaseBranch`, else `origin/HEAD`, for the diff-size, dependency and quick-lane checks alike (before, the dependency and quick-lane checks used the first protected branch). Every task gets a new branch; only a developer-declared `/quick` works on the current branch, and on the base branch it still creates a `fix/` or `chore/` branch. The README, the agent text and the code say quick lane (the command is `/quick`), and `tests/test_fast_lane.py` is now `tests/test_quick_lane_wording.py`. **Existing projects:** a repository whose `origin/HEAD` is not the branch its work starts from should set `diffBaseBranch` in `.ai-framework.json` (for example `origin/dev`); `protectedBranches` can be deleted from it. **After pulling:** uninstall and install the framework again (the hook template folder is rebuilt without `pre-commit`), and delete `.git/hooks/pre-commit` by hand in every repository that already has it, otherwise every commit there is blocked with "unknown hook".
- **The agent and skill set is decided, the `mutation-testing` skill is removed, and the stack file has one name (DEC-028, S.4, S.5, S.12f).** The six implementation agents stay as they are, and a test now fails when their permission `ask` rules drift apart; `plan-reviewer` stays; the `clean-code-*` skills and AGENTS.md rules 6, 7 and 10 stay. The `mutation-testing` skill, which no agent or skill loaded, is deleted (43 skills), and a test fails for any skill that nothing names. Agents and skills now name `project-overview/stack.md`, the file `first-run-analysis` really writes (two real projects have no `sub/stack.md`), and the skill template's `stack.md` moved up out of `sub/`. **Existing projects:** delete the old generated files (`docs/project-overview`, `docs/refactoring-plan.md`, `CONTEXT.md`, `_opencode.json`) and let the first-run analysis write them again under `.ai-framework/`.
- **The git hooks run as Python, and the agents' build-verify call works in a project (DEC-027, S.7).** `hooks/pre-commit`, `hooks/commit-msg` and `hooks/pre-push` are now one launcher under three names that runs `execution/verification/hook.py`, and `build-verify` is `scripts/build-verify.py`, which reads the lint, format and test commands of `.ai-framework.json` (exit codes: 1 lint, 2 format, 3 test failed, 4 cannot run). Before, the six implementation agents called `hooks/build-verify.sh` by a relative path that a project does not contain, so their self-check loop failed there. Behavior changes: the commit hooks need Python 3 and `aiFramework.root`, as pushes already did; `commit-msg` judges the first line that is not blank and not a comment; `pre-commit` protects `origin/HEAD` plus `protectedBranches` (the old `main master develop` list applies only where neither exists); `hooks/build-verify.sh` and `hooks/session-end.js` are deleted. **After pulling:** run `python setup.py` once. An existing repository keeps its old shell hooks, which still work, until you run `python setup.py --install-hooks <repo>`; that also removes its old `build-verify.sh`.
- **The framework's own generated files moved, and the README explains the folder (DEC-026, S.12e).** `docs/project-overview/` and `docs/refactoring-plan.md` of this repository are now in `.ai-framework/`, as in any project that uses the framework. The README has a new section, "The folder for generated files" (the default, the `generatedDir` key, what stays at fixed paths, and the three commands that move an existing project), and the structure block lists the folder.
- **Agents and skills look for the project files in the generated-files folder (DEC-026, S.12d).** `AGENTS.md` Check 1 now says how to find the folder (`generatedDir` in `.ai-framework.json`, default `.ai-framework/`) and looks for `project-overview/stack.md` there; the first-run skill, `/first-run`, the refactor planner and `improve-codebase-architecture` write and read the refactoring plan there, and the `Manual.md` step is gone from the first-run skill. **Existing projects:** until you move the files, the first-run check fires: run `mkdir .ai-framework`, `git mv docs/project-overview .ai-framework/project-overview` and, if present, `git mv docs/refactoring-plan.md .ai-framework/refactoring-plan.md` on a feature branch. Also: a test class no longer runs 19 preflight tests twice.
- **The runner looks for the project files in the generated-files folder (DEC-026, S.12c).** The runner preflight and the `qa` task message now use `.ai-framework/project-overview/` (or the folder in `generatedDir`) instead of `docs/project-overview/`, the benchmark fixtures follow, and the preflight message names the path it looked in. A folder name may hold only letters, digits, spaces and `.` `_` `-` `/`. A project whose files are still under `docs/` fails the runner preflight until you move them; agents still read `docs/project-overview/` until the text change (S.12d) lands, so do not run the runner or the benchmarks between the two.
- **The runner has a helper for the generated-files folder (DEC-026, S.12b).** `execution/runner/generated_dir.py` reads `generatedDir` from `.ai-framework.json`, uses `.ai-framework` when the key is absent, and refuses a value that is not a plain relative path inside the repository (absolute, `..`, backslashes, a link that leads outside, and a few more shapes). Nothing calls it yet: the runner follows in S.12c. No framework behavior changes.
- **The folder for generated files is decided (DEC-026, S.12).** Everything the framework generates in a project will live in `.ai-framework/` (or the path in `generatedDir` in `.ai-framework.json`): `docs/project-overview/` and `docs/refactoring-plan.md` move in, while `.ai-framework.json`, `opencode.json`, `AGENTS.md`, `CLAUDE.md`, `CONTEXT.md` and `_opencode.json` stay. There is no fallback and no migration command: after the text changes land you move an existing project's files yourself. Nothing is built yet: the helper, the runner, the text and the README follow. No framework behavior changes.
- **`/oversize` approves a branch that is over the changed-lines limit (DEC-025, S.6c).** After a push was blocked for size, type `/oversize <reason>`: the orchestrator measures the branch with the new `scripts/diff-size-check.py` (the count the push gate uses), asks whether to continue as one PR or split, and for one PR adds an empty commit with `Diff-Size-Approved: <lines> <reason>`, which the gate honors up to that number (S.6b). Splitting changes nothing in git: the architect step proposes the breakdown and you split the commits. No agent offers the command; only you declare it. `SKIP_DIFF_SIZE_CHECK=1` and the quick-lane limits are unchanged.
- **The push gate honors a reviewed exception to the changed-lines limit (DEC-025, S.6b).** A commit message of a branch may carry a line `Diff-Size-Approved: <lines> <reason>`; the limit for that branch is then the larger of `maxDiffLines` and the largest approved number, so the push passes up to that number and is blocked again above it. A line that starts that way without a whole number of 1 or more (at most 9 digits) and a reason now blocks the push and names the commit, so do not start another message line with those words. Nothing writes the line yet: the `/oversize` command comes in S.6c, and until then only the developer adds it by hand. `SKIP_DIFF_SIZE_CHECK=1` and the quick-lane limits are unchanged.
- **A reviewed override for the changed-lines limit is decided (DEC-025, S.6).** The limit stays `maxDiffLines` in `.ai-framework.json` (default 400). After a push is blocked for size, a developer who types `/oversize <reason>` will be asked to continue as one PR or split; continuing records a `Diff-Size-Approved: <lines> <reason>` trailer that the push gate honors up to that number. Nothing is built yet: the gate comes next (S.6b), then the command (S.6c). No framework behavior changes.
- **Plan status brought up to date (docs only).** `docs/transition-plan.md` now marks S.2, S.3 and S.8a to S.8f as done, counts 44 skills in S.5, lists the current `setup.py` lizard numbers in 5.3b, and records in S.7 the checked finding that the relative `hooks/build-verify.sh` path does not exist in a project. No framework behavior changes.
- **VS Code wiring no longer risks the settings file, and the two Copilot instruction files are one (S.10b, 5.3c).** `instructions/VSCODE.md` is removed (every rule in it was already in `COPILOT.md`), and the `COPILOT.md` header now says what `python setup.py` does: it adds the instruction files to the VS Code user settings and links `COPILOT.md` for IntelliJ on Windows; it writes no project file. `wire_vscode` reads `settings.json` as plain JSON, leaves a file with comments or trailing commas untouched (it prints the two settings to add by hand), keeps your own entries in the two settings, saves `settings.json.ai-framework.bak` once before the first change, and writes nothing when nothing changes. Run `python setup.py` again to drop the old `VSCODE.md` entry.
- **The validate_agents.py wrapper is removed, and so is the old delegation log script (DEC-024, S.10a).** Run `python tools/validate_framework.py`. `tools/test_gap1_delegation.py` was a manual script that `unittest` never ran and whose log patterns were unverified; it stays in git history (commit 5dff2c3).
- **The README explains every top-level folder, and a test keeps it that way (DEC-024, S.11).** The "Repo structure" block now covers `execution/`, `tools/` and `tests/`, drops the stale model note for `opencode.json`, and states why `scripts/` (helpers that run during a task) and `tools/` (maintainer tooling) are separate. `tests/test_readme_folders.py` fails when a tracked folder has no line there.
- **Folder layout decided (DEC-024, S.3).** The top-level folders stay, `scripts/` and `tools/` stay apart, and the README is to explain each folder (next PR). The audit file answers its five open questions and records how `wire_vscode` rewrites the VS Code settings file. No framework behavior changes.
- **A framework audit report is added (plan step S.2).** `docs/framework-audit-2026-11.md` lists, by reference counts and the files read, what each folder, agent and skill is used by, the duplicated or stale text, and the lizard debt; it feeds S.3 to S.5. No framework behavior changes.
- **Token Optimizer is removed from the framework (DEC-023, S.8f).** `python setup.py` no longer clones or mentions it, and the README and `docs/session-summary.md` no longer describe it. A clone in `~/.claude/token-optimizer/` stays until you delete it.
- **The graphify skill folder is removed (DEC-022, S.8e).** The rest of `skills/graphify/SKILL.md` is deleted with its folder, the two `.gitignore` lines for it are gone, and the README counts 44 skills. The clean slate is done; the new graphify integration is step S.13. The graphify CLI stays installed on the machine.
- **More of the graphify skill is removed (DEC-022, S.8d).** The next section of `skills/graphify/SKILL.md` is deleted, cut at a heading. The rest, the folder and two `.gitignore` lines follow in S.8e; the new integration is step S.13.
- **The graphify script and the end of its skill are removed (DEC-022, S.8c).** `scripts/graphify-smart-viz.sh` is deleted and `skills/graphify/SKILL.md` is cut after a heading; its description now says it is removed, so it is not offered during the transition. The rest of the skill, the folder and two `.gitignore` lines follow in S.8d and S.8e; the new integration is step S.13.
- **The web-research-specialist description is back on one line.** A web edit had turned it into a folded YAML block, which the strict frontmatter parser does not read, so the validator crashed on `main`. The text is unchanged.
- **The graphify references are removed (DEC-022, S.8b).** `python setup.py` no longer installs or wires graphify and `--verify` no longer reports it; `first-run-analysis` no longer builds, wires or commits a graph; `zoom-out`, `instructions/CLAUDE.md`, the `skill-routing` rules and the README no longer mention it. `skills/graphify/`, `scripts/graphify-smart-viz.sh` and two `.gitignore` lines stay until S.8c to S.8e, and the new integration is step S.13. The graphify CLI stays installed on the machine.
- **ccusage is removed from the framework (DEC-021, S.8a).** `python setup.py` no longer installs or checks it, and the `monitoring/` folder and its row in `docs/session-summary.md` are gone. `python setup.py --verify` prints the same as before. A global `ccusage` that an earlier setup installed stays on the machine.
- **DEC-021 and DEC-022: ccusage is removed, graphify is rebuilt.** The decision records and the plan steps are added (S.8a to S.8e, S.13): ccusage goes completely; the old graphify implementation is removed during the transition and replaced by a new one that keeps the graph current through graphify's git hooks without committing it. Until S.8b is merged, `python setup.py` and `first-run-analysis` still wire graphify the old way. No framework behavior changes in this PR.
- **The qa task message names the shell rules of a headless run.** `QA_TASK_MESSAGE` now tells the agent to read files with the read, glob and grep tools and to use bash only for the project's test command, as one plain command. In the first qa benchmark a chained exploration command was denied (F78), and two haiku runs then wrote tests without running them. The reviewer message is unchanged.
- **The title case rule is stated in the qa benchmark fixture.** `src/title.ts` of the case `title-case-private-helper` now says that small words stay lower case except the first word, because one run wrote a correct test for a rule the file never stated. The planted defect is unchanged. No framework behavior changes.
- **qa benchmark runner.** `python -m execution.runner.qa_benchmark` runs the `qa` role on the cases of `qa_cases.py` with different models. A run passes when a test file was added, the tests pass on the correct project, the same tests fail on the copy with the planted defect, and no production file changed; `NEEDS_DEVELOPER` is counted on its own. `make_bench_root` takes an optional `role` (the default is unchanged). No framework behavior changes.
- **qa benchmark cases.** `execution/runner/qa_cases.py` holds two TypeScript cases for the `qa` role (a helper with a zero guard, and a helper whose parts are not exported, which tempts a production edit), each with a copy that has one planted defect. The scoring and the runner follow in the next PR. No framework behavior changes.
- **The runner keeps the text of the files a write role changed.** `run_facts` reads the added and modified files (size-limited) right after the second snapshot, and `Outcome.files` carries them, because the copy of the target is deleted when the run ends. The `qa` benchmark needs them to run the written tests against the correct and the planted-bug code. The RunRecord is unchanged.
- **Phase S added to the transition plan.** The developer's simplification items (a logged override of the changed-lines limit, hooks in Python, fewer and better placed folders, fewer agents and skills, a review of the framework itself) become decisions first and then one change per PR; comparing with other repositories waits until the plan is finished. No framework behavior changes in this PR.
- **Headless runs deny what nobody can answer (F78).** The per-run copy of an agent file that the runner writes now turns the bash catch-all `ask` into `deny` and starts its `external_directory` map with a catch-all `deny`, because an `ask` that nobody can answer ends a headless run without a reply (F13). Live agent files are unchanged. In the reviewer benchmark 10 of 42 runs were auto-rejected before the change and none after it. The benchmark reviewer no longer runs tool probes such as `jf`.
- **Diff size in the push gate (DEC-020, F68).** The 400-line check moved from the shell hook into the Python gate (`checks/diff_size.py`). The base is `diffBaseBranch` or `origin/HEAD`; with neither the push is blocked instead of skipped, so it works from worktrees. `maxDiffLines` must be a positive whole number. Lines that start with `+` or `-` now count. `SKIP_DIFF_SIZE_CHECK=1` still skips only this check. Run `python setup.py --install-hooks <repo>` in each repository to get the slimmer hook.
- **Coverage minimum per repository.** `.ai-framework.json` may set `coverage.minChangedLines` (a whole number from 0 to 100; default 90, 0 means no minimum). `code-reviewer` Stage 2 applies it and the pre-push gate blocks a value that is not valid. It replaces three rules that disagreed (90% of changed lines, no regression, no decrease from a baseline).
- **`build-verify` fails closed.** The pre-push hook now blocks, with a fix message, when `build-verify.sh` is missing next to it, when `.ai-framework.json` is missing, or when it has no lint, format or test command; before, each case printed a warning and let the push through (F14, DEC-015 point 3). `SKIP_BUILD_VERIFY=1` and `--no-verify` still bypass it, and a repository with nothing to verify can set `"test": "true"`.
- **Push gate wiring.** `hooks/pre-push` is a thin shell edge: it runs `execution/verification/run.py` from the folder in the global git setting `aiFramework.root` (written by `python setup.py`), then the build-verify part. It blocks with a fix message when that folder or a working Python 3 is missing. `python setup.py --install-hooks <repo>` installs the hooks in an existing repo (a differing hook is saved once as `.bak`; it refuses when `core.hooksPath` is set). The git template now holds plain copies refreshed on every run, not hard links (they do not survive `git pull`), and the `.bak` files every new repo inherited are gone. `--verify` reports the hook interpreter, lizard, jscpd and hook drift. `hooks/install-hooks.sh` is removed.
- **Framework hardening and verification (Phase 1 of the transition plan).** `tools/validate_framework.py` (renamed from `validate_agents.py`, which stays as a wrapper) now checks frontmatter strictly, optionally checks live model ids, enforces the read-only rule (`edit: deny` needs `write` and `task` denied), checks `execution/policy.json` (approved and experimental models, independence rules between agents), rejects concrete model ids in `roles/`, `verification/` and `execution/schemas/`, and lints `opencode.json` (catch-all first, publishing commands denied). A `unittest` harness runs the validator against the real repo: `python -m unittest`. See `docs/transition-plan.md` and DEC-015 to DEC-018.
- **Approval checkpoints and the committer (DEC-017).** Two approval checkpoints (the spec; the high-level design with the PR breakdown) and three control points (publishing, third parties, a new task on an existing branch). The orchestrator is the only agent that commits; the validator checks the extra denies it needs and that its bash fallback is `deny`.
- **Fast lane (DEC-018).** New `/quick <description>` command for a change the developer declares small. It skips the spec grill, high-level design, plan review and PR breakdown, and keeps review, QA and the gatekeeper. `scripts/quick-lane-check.py` ends the lane at more than 3 files or 60 changed lines, or when a manifest, lockfile or `.ai-framework.json` changes. The commit carries a `Lane: quick` paragraph.
- **One branch question.** Check 2 in `AGENTS.md` is the single place that asks it, and only the orchestrator asks. `git-context.py` reports how many commits the branch is ahead of the base, and plain "stay" is offered only at 0. Implementation agents stop and tell the orchestrator instead of asking.
- **Scripts replace PowerShell snippets.** `scripts/git-context.py` replaces `git-context.ps1` (removed): `$env:USERPROFILE` expands to nothing in the bash tool. Script calls in agents, skills and `AGENTS.md` now use `python "$HOME/.config/opencode/scripts/<name>.py"`, and the validator rejects `$env:` there. This supersedes the `git-context.ps1` wording in older entries and in DEC-012 and DEC-013, which stay as history.
- **`scripts/static-analysis.py`.** Runs lizard (as `python -m lizard`, so PATH does not matter) and jscpd with the console reporter, writes nothing into the project, and reports `PARTIAL` when duplication could not be analyzed (inputs below the minimum block size) instead of passing silently. `code-reviewer` and the `static-code-analysis` skill call it.
- **Permission fixes.** An agent's own `"*"` rule overrides the global rules, so the seven agents with an `ask` fallback now allow `git-context.py`, and `qa` also allows the common test runners (node, npm, vitest, jest, mvn, gradle). The validator checks both.

## v1.9.0 — RTK removed from the framework entirely; broken session-end.js hook removed

- **`hooks/session-end.js` never actually worked, even before the file
  itself went missing.** The file was gone, but investigation found the
  bigger problem: Claude Code hooks require an explicit registration in
  a `settings.json` `"hooks"` block (event, matcher, command) — no such
  registration existed anywhere in this repo. `setup.py` was symlinking
  the script into `~/.claude/hooks/` the same way it links `agents/`,
  `skills/`, `commands/`, but a symlinked script alone does nothing
  without that registration. Rebuilding this properly would mean: a real
  Stop-event script, plus safe additive JSON-merge logic in `setup.py`
  to add a `hooks.Stop` entry into a real user's `~/.claude/settings.json`
  without clobbering their existing settings — real, ongoing complexity
  for a narrow safety-net case the `handoff` skill already covers when
  explicitly invoked. It also would have been Claude-Code-only, working
  against this framework's multi-tool-support principle (opencode is the
  documented primary tool). Removed rather than rebuilt: the dangling
  symlink entry in `setup.py`, and all references in `README.md` and
  `docs/session-summary.md`.

- **RTK's auto-install (`install_rtk()`) never actually succeeded on at
  least one contributor machine** — `bin/` (where the binary lands)
  was confirmed empty despite `setup.py` reporting no error, and every
  session log showed `[rtk] rtk binary not found in PATH — plugin
  disabled`. Root cause, confirmed via a matching public report: RTK's
  Windows release binary is flagged by Microsoft Defender as
  `Trojan:Script/Wacatac.H!ml` when downloaded fresh from GitHub
  Releases — almost certainly a false positive, but it silently blocks
  or quarantines the install with no visible error in `setup.py`'s own
  output.
- The integration code itself (`wire_rtk()`, calling
  `rtk init -g --opencode --auto-patch`) was confirmed correct and
  current against RTK's own documented install flow — this was not a
  stale-integration bug, only a download/AV problem.
- Given the install path is unreliable in exactly the environment this
  framework targets (Windows, corporate/managed endpoints where AV
  policy isn't something a `setup.py` run can control or work around),
  RTK has been removed entirely rather than left as a silently-broken,
  always-disabled dependency. Removed: `install_rtk()`, `configure_rtk()`,
  `wire_rtk()`, `RTK_CONFIG`/`RTK_CONFIG_CONTENT`/`RTK_BIN_DIR`/`RTK_EXE`/
  `RTK_URLS`, the `rtk` key from `detect()`, the `@RTK.md` import in
  `instructions/CLAUDE.md`, and all references in `README.md` and
  `docs/session-summary.md`.
- If RTK's Windows AV issue is resolved upstream in the future and
  reintroducing it becomes worthwhile, treat this as a fresh
  integration rather than reverting this commit — RTK's own install
  process has changed over time (see the `rtk init -g` step, not
  present in earlier versions) and should be re-verified against
  current upstream docs rather than assumed unchanged.

### CRLF fix actually applied this time; stale installed `pre-push` hook fixed

- **The "v1.8.0" entry below claiming `.gitattributes` was added to fix CRLF
  corruption was inaccurate — it was never actually committed.**
  `git log --all -- .gitattributes` showed zero history for that file
  before today. That changelog entry described a fix that was written up
  but never landed.
- **The repository content itself was never corrupted.** Verified via
  `git cat-file -p HEAD:hooks/pre-push`, which reads the raw committed
  blob independent of any working-tree checkout filter — it was already
  pure LF. The CRLF that showed up in working-tree checkouts was a
  checkout-time artifact of `core.autocrlf=true` with no `.gitattributes`
  to override it, not repository-level damage.
- **`.gitattributes` now actually added** (`* text=auto eol=lf`) and
  committed.
- **`core.autocrlf=true` did not yield to `.gitattributes`' `eol=lf`
  on `git checkout-index -f -a` or even a plain `git reset --hard`**,
  despite `git check-attr` confirming the attribute resolved correctly
  for the file. Fixed by disabling `core.autocrlf` locally
  (`git config core.autocrlf false`) rather than relying on `eol=lf` to
  override it — the two together are a known source of exactly this kind
  of silent inconsistency. Forcing an already-checked-out repo to
  actually re-apply the corrected filter required emptying the index
  first (`git rm -r --cached .`) before `git reset --hard` — a plain
  `git reset --hard` alone left stale CRLF files untouched, since git
  skips re-smudging a file whose tracked blob hasn't changed.
- **Separately discovered while investigating, not part of the original
  scope: the actually-installed `.git/hooks/pre-push` on at least one
  contributor machine was a stale 2,722-byte version, vs. the current
  9,159-byte tracked source.** This means the v1.8.2 (DEC-012) push-gate
  ordering fixes — and possibly other changes — were never actually
  running there, silently, because `hooks/install-hooks.sh` had not been
  re-run since that hook grew. `pre-commit`, `commit-msg`, and
  `build-verify.sh` were checked and confirmed NOT stale (byte-identical
  to source) on that same machine — this was specific to `pre-push`.
  **`install-hooks.sh` currently has no mechanism to detect or warn that
  an installed hook is stale relative to its source** — worth a dedicated
  DEC if this is addressed.

## v1.8.2 — 2026-09-03 — `/review` dispatch, permission-ordering, and script-invocation fixes (DEC-012)

- **`commands/review.md` and `commands/task.md` were missing an `agent:`
  frontmatter field**, causing both to run under opencode's generic
  built-in `build` agent instead of `orchestrator` — none of the
  framework's Check 1/2, routing, or permission logic was ever actually
  engaged for either command. Fixed by adding `agent: orchestrator` to
  both. Added a new review-only entry point section to `orchestrator.md`
  so `/review` enters at Step 6 (skipping the full task-clarification
  flow) instead of starting at Step 1.
- **Permission rule ordering was backwards in every agent's
  `permission.bash` block** — catch-all `"*"` was listed last, and per
  opencode's own last-match-wins evaluation, this silently overrode every
  specific `allow`/`deny` rule before it, for both chained and unchained
  commands. Fixed in `orchestrator.md` and `code-reviewer.md` (broadest
  → narrowest, catch-all first, specific `allow` rules last). **Not yet
  applied to the remaining 13 agent files** — flagged as an outstanding,
  unverified gap in DEC-012.
- **Added `AGENTS.md` Rule 1 sub-rule: one bash command per tool call,
  never chain** — a chained call (`;`, `&&`, `|`) matches no
  single-command permission rule and fails outright in headless sessions
  with no one to answer the resulting `ask` prompt.
- **Added `scripts/git-context.ps1`** — deterministic, fixed script
  returning `git status` + `git branch --show-current` in one call,
  removing the motivation to chain. Wired into `setup.py`'s global link
  table (`~/.config/opencode/scripts`, `~/.claude/scripts`) via a new
  `SCRIPTS` constant. Windows/PowerShell only for now — cross-platform
  equivalent not yet built.
- **Standardized the script's invocation string** on
  `powershell -File "$env:USERPROFILE\.config\opencode\scripts\git-context.ps1"`
  after finding `~`-prefixed paths don't reliably expand when passed as a
  literal argument to an external process in Windows PowerShell (unlike
  `$env:USERPROFILE`, genuine string interpolation). `AGENTS.md` and both
  agents' permission blocks now require this exact string verbatim.
- See `docs/decisions/DEC-012-review-pipeline-permission-fixes.md` for
  full diagnosis, options considered, and outstanding gaps.

## v1.8.1 — 2026-08-30 — opencode-usage removed, pre-push reflog-evidence fix (DEC-010)

- **Removed `opencode-usage` and `monitoring/model-policy-check.js`.** The
  policy check was the only consumer of `opencode-usage` data, and
  `opencode-usage` was the only reason that dependency existed — removing
  both together, not deprecating one and orphaning the other.
  `install_opencode_usage()` and its call site/verify-mode check are gone
  from `setup.py`; `ccusage` (cross-tool token/cost dashboard) is unaffected
  and remains the framework's monitoring tool — see `monitoring/README.md`.
  If per-agent model-policy enforcement is wanted again later, it needs a
  different data source: `opencode-usage` installs hit a hard TLS-trust wall
  on networks with corporate TLS-inspection proxies (`uv`'s bundled
  cert store doesn't trust an intercepting proxy's CA by default), which is
  what surfaced this dependency was worth cutting rather than working around.
- **Fixed reflog-evidence resolution in `hooks/pre-push`'s diff-base
  detection (DEC-010).** Two bugs found via smoke test on `real project`:
  (1) reading the target branch's own reflog for a `Created from` entry
  silently failed for the common `git checkout -b <name>` case with no
  explicit start-point, which records the literal string `Created from
  HEAD` and ends up diffing a branch against itself (always 0 changed
  lines, no error) rather than against its real base; (2) the fix for that
  used `/` as a `sed` delimiter, which broke on any branch name containing
  `/` (e.g. `feature/x`, `test/reflog-base2` — a common naming convention).
  Now reads `HEAD`'s own reflog for `checkout: moving from <X> to
  <branch>`, which reliably names the real source regardless of start-point,
  and uses `#` as the sed delimiter. Falls through to the existing honest-
  skip message if no reflog evidence exists at all — the DEC-009
  never-guess principle is unchanged. Known remaining limitation, not
  fixed: a branch name containing regex metacharacters could still break
  the `grep -E` match; flagged for a future DEC if it surfaces. See
  `docs/decisions/DEC-010-reflog-evidence-fix.md`.

## v1.8.0 — critical CRLF fix, folder reorg, graphify sync gaps closed

> **Correction (see Unreleased above):** the `.gitattributes` fix
> described below was never actually committed — verified via
> `git log --all -- .gitattributes` showing no history for that file
> until the real fix landed later. The rest of this entry (folder reorg,
> `skills/graphify/SKILL.md` fixes) is accurate; only the CRLF/`.gitattributes`
> claim was wrong.

- **Critical: every file touched since v1.5.0 had been silently corrupted
  to CRLF line endings** (almost certainly a Windows-based merge with
  `core.autocrlf`). Verified this wasn't cosmetic — `hooks/pre-push`,
  `hooks/install-hooks.sh`, and `build-verify.sh` were actually broken,
  failing with `\r: not found` and syntax errors when run. This means the
  structural push-gate enforcement from v1.6.0 was likely non-functional
  since it landed. Normalized every affected file back to LF and verified
  each script parses and runs again.
- **Added `.gitattributes`** — enforces LF for `.sh`/`.py`/`.md`/`.json`
  and the extension-less hook files, regardless of contributor OS. Root
  cause fix, not just a one-time cleanup — prevents this from recurring.
- **`.gitignore`** — added `/git-template/` (generated by `setup.py`,
  possibly machine-specific — was never ignored, so it was one `git add -A`
  away from getting committed) and `__pycache__/`/`*.pyc`.
- **Folder reorg**: moved `scripts/hooks/build-verify.sh` → `hooks/build-verify.sh`
  (co-located with `pre-push`, which is the only thing that uses it — the
  nested nested `scripts/hooks/` location added a folder for no reason) and
  `scripts/hooks/graphify-smart-viz.sh` → `scripts/graphify-smart-viz.sh`
  (it isn't a git hook at all, was only filed under "hooks" by accident of
  naming). `add_git_template()` simplified accordingly — `build-verify.sh`
  is now just one more entry in the existing hook-copy loop instead of a
  separate special-cased copy step. `hooks/install-hooks.sh` updated to
  install it too. Re-verified end-to-end after the move: `add_git_template()`
  run in an isolated `$HOME`, a real `git init` against the resulting
  template, and a genuinely failing test correctly blocking a real push —
  all three still pass after the reorg.
- **`skills/graphify/SKILL.md`** — was understating what `graphify hook
  install` actually wires (it's post-commit **and** post-checkout, not
  commit-only) and never instructed committing `graphify-out/` to git —
  without that, `git pull` never propagates a fresh graph, since there's no
  hook for "someone else's commits arrived." Both fixed; `first-run-analysis`
  Step 7 now commits the initial graph alongside `.ai-framework.json`.
- All content changes from v1.5.0–v1.7.1 were verified byte-identical once
  CRLF was stripped — nothing was actually lost in the earlier corruption,
  only line endings.

## v1.7.1 — same Windows-path bug fixed in a second installer

- **`install_opencode_usage()`** had the identical Windows-unsafe pattern
  CodeRabbit fixed in `install_graphify` (`installer.endswith("uv")`,
  which is `False` for a real Windows path like `uv.exe` since it's a
  substring match, not a filename match) — never caught because it was
  outside the scope of the graphify work. Fixed to the same
  `Path(installer).name.lower()` pattern already used in `install_graphify`,
  plus added the same missing post-install verification (`opencode-usage`
  resolvable on PATH after install, not just assumed from a zero exit code).
  Swept the rest of `setup.py`'s installers (`install_rtk`,
  `install_token_optimizer`, `install_ccusage`) — none share this pattern.

## v1.7.0 — trimmed build-verify output, API-key references fully swept

- **`scripts/hooks/build-verify.sh`** — failing-stage output is now trimmed
  to the last ~40 lines by default (`--trim-lines N` to override), instead
  of dumping a full test-suite log back into the agent's context on every
  retry. Full output is always written to `.git/build-verify-logs/<stage>.log`
  regardless, and the path is printed — `--full` shows it inline instead of
  trimmed. Verified: a 101-line noisy failure trims to 46 total lines by
  default, `--full` returns all of it, the log file always retains the
  complete output.
- **`skills/build-verify/SKILL.md`** — updated to use the trimmed tail for
  normal retries, and only pull `--full` output once, for the 3rd-failure
  escalation report — matches the "same session ID, don't re-derive context
  every retry" principle without also re-injecting full noise every retry.
- **CHANGELOG.md** — reworded the v1.3.0 entry to describe the removed
  script's requirement without repeating the literal env var name. Full
  repo sweep confirms no remaining file, folder, or doc references or
  requires an Anthropic API key anywhere.

## v1.6.0 — build-verify enforced structurally, not just by instruction

- **Fixed a pre-existing bug in `add_git_template()`** — the git template
  directory was created but never populated with the actual hook scripts,
  so `init.templateDir` had nothing to apply; every new repo silently got
  no hooks at all. Now copies `pre-commit`/`commit-msg`/`pre-push` (and
  `build-verify.sh`) into the template on every `python setup.py` run.
- **Fixed a second pre-existing bug in `hooks/install-hooks.sh`** — pointed
  at `scripts/hooks/` for source files that actually live in `hooks/`,
  so it always printed "not found — skipped" for all 3 hooks regardless
  of context.
- **`hooks/pre-push` now runs `build-verify` structurally**, after the
  existing branch-protection check. This is the actual point of this
  release: the agent-side loop added in v1.5.0 was still instruction-level
  (an agent is told to run it and trusted to report honestly). This hook
  is not — it runs on the human's real `git push`, outside any agent's
  control, reading commands from `.ai-framework.json` at the project's
  own repo root. Missing file/commands → skipped with a note (doesn't
  block projects that haven't run first-run analysis yet). Escape hatch
  for emergencies: `SKIP_BUILD_VERIFY=1 git push` (branch protection still
  applies regardless).
- **`first-run-analysis`** now writes `.ai-framework.json` per repo
  alongside `stack.md`, from the same detection pass — one source of
  truth for both the human-readable commands in `stack.md` and the
  machine-readable ones the hook reads.
- **`skills/build-verify/SKILL.md`** — documents both layers explicitly:
  agent-side loop for fast feedback, git hook for actual enforcement.
- **README** — new Check 6 ("the push gate is actually enforced, not just
  instructed") verifies this without involving the AI tool at all.

## v1.5.0 — separated builder from self-correction (build-verify)

- **Added `skills/build-verify/SKILL.md`** and **`scripts/hooks/build-verify.sh`**
  — a deterministic lint → format → test gate for implementation agents,
  separate from the agent that writes the code. Pass/fail comes from the
  actual exit code, never the builder's own read of its output — same
  reasoning as why `code-reviewer` doesn't let an agent review its own PR,
  applied one step earlier in the loop.
- **Bounded retries with mandatory escalation**: 3 attempts per stage, then
  stop and report to the developer with the raw output from all 3 attempts
  — no silent 4th retry. A capped loop that escalates honestly beats an
  uncapped loop that burns tokens hoping to get lucky.
- **Wired into `backend`, `frontend`, `frontend-error-fixer`, `api`, `db`,
  `ui`** — each now loads `build-verify`, has a narrow permission grant for
  `scripts/hooks/build-verify.sh` (so the loop doesn't hit a confirmation
  prompt on every retry), and runs it before declaring work done, replacing
  each agent's previous ad hoc "run the linter"/"confirm the build passes"
  instruction.
- **`code-reviewer`'s Stage 1** now documented as a safety net rather than
  the primary lint gate — by the time review starts, build-verify should
  already have passed.
- **`project-overview/sub/stack.md`** — added explicit Lint/Format/Test
  command fields (exact runnable commands, not just tool names), since
  build-verify needs something it can literally execute.
  `first-run-analysis`'s detection tables updated to populate them.

## v1.4.0 — review output grouped by file, review someone else's branch documented

- **`agents/code-reviewer.md`** — output format restructured to group
  findings by file, then by line, instead of by severity category. Reads
  like inline PR review comments anchored to their location instead of a
  flat blocking/non-blocking list.
- **Optional inline GitHub PR comments** — documented, not automatic.
  `code-reviewer` remains read-only; posting through `gh pr review`/`gh api`
  only happens if you ask for it after `/review` finishes, and goes through
  the agent's existing `"*": ask` permission gate (confirmation required).
- **`README.md`** — documented reviewing a colleague's pushed branch
  (`git fetch` + `git checkout -b <branch> origin/<branch>` + `/review`,
  same as your own branch since the diff is always taken against the
  protected base, not your local history).

## v1.3.0 — removed `ci/review.js`

- **Removed `ci/` entirely** (`ci/review.js`, `ci/README.md`). It was the
  only thing in the framework requiring a separate Anthropic API account and
  billing — a headless script calling the raw Messages API directly for CI
  pipelines with no interactive session. Superseded by documenting `/review`
  properly instead: it runs the identical checklist (same skills, same
  agents) from your existing Claude Code/OpenCode session, with no separate
  key or account.
- **`README.md`** — added step-by-step `/review` usage under "Everything you
  can trigger manually" (branch you should be on, commit-before-review,
  same-session-or-new, how the diff base is determined).
- If you need unattended CI review without an API key, see Anthropic's
  official `claude-code-action` (OAuth token via `claude setup-token`,
  Pro/Max subscribers) — not wired into this framework, evaluate
  independently before adopting since OAuth billing behavior in CI has open
  reports as of early 2026.

## v1.2.0 — Graphify integration

- **Added Graphify** (`skills/graphify/SKILL.md`) — local, deterministic
  code knowledge graph (tree-sitter AST, zero LLM cost for code). Agents
  query it (`graphify query`/`graphify path`/`graphify explain`) instead of
  reading files one by one to figure out structure.
- **Wired into `setup.py`** (`install_graphify`/`wire_graphify`) — installs
  the CLI via `uv`/`pipx` and registers the skill globally, alongside
  RTK/Token Optimizer in the "Token usage reduction" section of `README.md`.
  Two steps remain per-project (not global, run once inside each opened
  repo): `graphify <platform> install` (always-on nudge) and
  `graphify hook install` (keeps `graphify-out/graph.json` current on
  commit).
- **`scripts/hooks/graphify-smart-viz.sh`** — auto-skips `graph.html`
  generation past ~5000 nodes (configurable via `GRAPHIFY_VIZ_NODE_LIMIT`),
  since the visualization becomes unusable at that size; `GRAPH_REPORT.md`
  and `graph.json` are still generated regardless of size.
- **`zoom-out` / `first-run-analysis`** — both now prefer the graph over a
  manual read sequence / file sampling when it's available, falling back to
  the original behavior otherwise.

## v1.1.0 — agent consolidation, monitoring, install reliability

- **Added cross-tool token monitoring (`ccusage`).** Wired into `setup.py`
  (`install_ccusage`) alongside `opencode-usage` (`install_opencode_usage`),
  not replacing it — they answer different questions. `ccusage` reads local
  usage logs from Claude Code, Codex CLI, OpenCode, Gemini CLI, and Copilot
  CLI, giving one command family (`ccusage daily/weekly/monthly/session`)
  across whichever tool a developer actually used that day. `opencode-usage`
  stays as the engine behind `monitoring/model-policy-check.js`: it's the
  only one that reads OpenCode's own per-agent metadata — `ccusage`'s
  `agent` field means "which coding tool," not "which OpenCode subagent"
  (verified against ccusage's actual `--json` output before wiring; these
  were initially assumed interchangeable, corrected before implementing).
  Known gap, documented in `monitoring/README.md`: `ccusage`'s Copilot
  support covers the Copilot CLI, not the IntelliJ/VS Code IDE extensions
  this framework also wires into.
- **Added `monitoring/model-policy-check.js`** — cross-references actual
  per-agent model usage against each agent's own `model:` frontmatter
  declaration (no separate policy table to keep in sync). Tested end-to-end
  against a mocked `opencode-usage` output including a deliberate mismatch
  case; correctly flagged it and cleared the rest.
- **Added `ci/review.js`** — headless CI code-review runner (Stage 1:
  prints a structured verdict to stdout + a log file; hand-paste into your
  PR/MR for now). Runs the same checklist as `agents/code-reviewer.md`,
  loading its declared skills directly rather than reimplementing them, with
  one addition: checklist items that assume a spec/HLD from the interactive
  `/task` flow are explicitly treated as N/A in headless mode instead of
  failing. No `@gatekeeper` step (validates against task-flow state that
  doesn't exist for an arbitrary PR) and no branch guard (nothing to guard
  in CI). Zero npm dependencies — native `fetch`, Node 18+. Stage 2
  (auto-post via `gh pr comment` / GitLab's notes API) sketched at the
  bottom of the file, not wired yet.

- **Dropped Cursor and Windsurf support.** They were never actually wired by
  `setup.py` (not in `detect()` or `build_links()` at all) — `CURSOR.md` and
  `WINDSURF.md` were dead files nothing ever installed. Deleted both, along
  with `SHARED.md`/`SHARED-reference.md` (their only real consumers besides
  an also-unused `instructions/wrappers/` folder — every live tool integration
  already points straight at root `AGENTS.md`/`AGENTS-reference.md`). Net:
  4 files + 1 folder removed, zero functional change, one less place for
  rules to silently drift out of sync (this is what caused the linter
  references to go stale in `SHARED.md` before being caught above).

- **Agent consolidation:** merged `linter` into `code-reviewer` (16 → 15 agents).
  `code-reviewer` now runs lint/security detection as Stage 1, then review as
  Stage 2, in one pass — removes a duplicate `static-code-analysis` invocation
  that both agents were separately running. Updated: `orchestrator.md` (Steps
  6-7 merged), `gatekeeper.md`, `AGENTS.md` Rule 9, `AGENTS-reference.md`,
  `SHARED.md`/`SHARED-reference.md`, `commands/review.md`, `commands/task.md`,
  `CURSOR.md`, `WINDSURF.md`, and the skills that referenced the linter agent
  by name (`static-code-analysis`, `linting-tools`, `xray-scanning`, `caveman`,
  `project-overview/sub/tooling.md`). Tradeoff: lint/security scanning now runs
  on `code-reviewer`'s Sonnet tier instead of the old Haiku-tier `linter` —
  fewer agent hops, slightly higher per-PR cost on that step.
- **Fixed double skill-routing:** `skill-rules.json` (fuzzy keyword/intent
  matching) and each agent's own hardcoded "Always load" list were both firing
  inside the structured task flow, stacking skills on top of each other.
  `skill-rules.json` is now explicitly scoped to ad-hoc/off-workflow requests
  only (AGENTS.md/SHARED.md Rule 8 rewritten); inside `/task`, each agent's own
  list is sole authority. Added `$config.maxMatchesPerRequest: 3` (priority-
  ordered cutoff) to `skill-rules.json` for the ad-hoc case.
- **Removed the redundant task-type skill-routing table** from
  `AGENTS-reference.md` and `SHARED-reference.md` — it duplicated
  `skill-rules.json` (which itself says it was meant to replace that table;
  the replacement was never finished until now).
- **Removed Headroom** — dropped from the token-reduction stack (now RTK +
  Token Optimizer only). Removed `install_headroom()`/`wire_headroom()` from
  `setup.py`, its row from the README token-reduction table, and its
  troubleshooting entry.
- **`setup.py` no longer requires admin rights / UAC elevation.** Removed
  `_enable_developer_mode_windows()` (registry write + UAC-elevated
  PowerShell attempt) — corporate/locked-down machines were failing exactly
  where this ran. File symlinks silently fall back to copies as before; the
  script no longer tries to fix that itself.
- **`gh` CLI: detect-only, no auto-install.** Removed the `brew`/`winget`
  install attempts (`install_gh()` → `check_gh()`) — same reasoning as above.
  The framework already degrades gracefully without `gh` (AGENTS.md Check 4:
  push, then open the PR manually).
- **Added `python setup.py --verify`** — read-only status check (symlink/copy
  drift via content hash, `gh` presence) that can be re-run anytime without
  touching any files.
- **Added a single "Action required" summary block** at the end of setup
  output — anything the developer needs to do themselves (missing `gh`,
  no symlink privilege, stale copies) is now collected and printed once,
  instead of scattered mid-log warnings that were easy to miss.
- Deleted `enable-dev-mode.ps1` (dead file, no longer called).
- Per-agent model tiers (Opus/Sonnet/Haiku based on task complexity)
- Token monitoring: opencode-tokenscope, opencode-usage wired via setup.py
- Guarded commit/push/PR flow (Check 4 in AGENTS.md)
- Rule 14: auto-trigger caveman + handoff at context budget threshold
- 8 skills set to disable-model-invocation: true
- Quick reference sections on all skills > 40 lines
- All agents load project-overview sub-files selectively
- Token reduction stack: RTK + Token Optimizer

## v1.0.0 — initial stable baseline

- 16 agents, 39 skills, 4 slash commands
- OpenCode as primary tool, global wiring via setup.py
- AGENTS.md with 14 rules (XML-tagged)
- Per-agent model tiering
- Branching policy enforced via Check 2
- Post-implementation pipeline: linter → code-reviewer → qa → gatekeeper
- session-end.js hook for auto session summary