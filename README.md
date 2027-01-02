# ai-framework

**Version 2.0.0** — see [`CHANGELOG.md`](CHANGELOG.md) for what changed. The
same version prints at the top of every `python setup.py` / `python setup.py
--verify` run, so your installed copy and this README never disagree about
which version you're on.

An agentic development framework that makes AI coding tools behave like a senior
developer — safe git practices, clean code enforcement, agile vertical PRs.
Branch creation and the commit → push → draft PR sequence run automatically;
merges, force-pushes, and marking a PR ready-for-review always stay yours.

Install once. Open any project folder. Framework is active.

---

## Start here

| Must know | Deeper knowledge |
| --- | --- |
| [Rules to know first](#rules-to-know-first) | [How tool selection works](#how-tool-selection-works) |
| [Install](#install) | [Is it working? 6 steps](#is-it-working--6-steps) |
| [Where configuration lives](#where-configuration-lives) | [Repo structure](#repo-structure) |
| [Project or framework: which wins](#project-or-framework-which-wins) | [Agent and skill trigger reference](#agent-and-skill-trigger-reference) |
| [Everything you can trigger manually](#everything-you-can-trigger-manually) | [Common problems](#common-problems) |

## Rules to know first

> [!IMPORTANT]
> Merging, force-pushing and marking a PR ready for review are always yours.

> [!WARNING]
> Never put a token in a project file or a chat. At a permission prompt prefer **Allow once**: "Allow always" lasts until restart and overrides blocks.

> [!TIP]
> Restart OpenCode after `git pull`. Keep the framework folder on `main`: your tools run whatever is checked out there.

> [!NOTE]
> The VS Code **Agents window** is not supported: none of the framework's permission rules apply there.

## Where configuration lives

**On your machine (the user), for every project:**

| Location | What it holds |
| --- | --- |
| `~/.config/opencode/` | Links to the framework: `opencode.json` (permissions), `AGENTS.md`, agents, skills, commands |
| `~/.config/opencode/opencode.jsonc` | Machine-only settings, such as the Git Bash path on Windows |
| `GITHUB_TOKEN`, `ADO_PAT` environment variables | Tokens for pull requests and work items |
| JFrog CLI configuration (`jf c add`) | JFrog server and access token |

**In each repository:**

| Location | What it holds |
| --- | --- |
| `.ai-framework.json` | The repository's settings |
| `.ai-framework/` | Generated files; `project-overview/stack.md` lists the stack and the project's own skills and docs |

### Settings levels

A `.ai-framework.json` can sit at three levels. **The closest one that names a key wins**; leave a key out to inherit it. An empty value counts: `"watches": []` in a repo turns Xray off there.

| Level | File | What it may set |
| --- | --- | --- |
| Repo | in the repository | everything |
| Project | the nearest folder above the repository, such as a workspace folder | the settings marked "project" below |
| User | `~/.ai-framework.json` | personal preferences only, so it cannot loosen a repository's checks |

Without the two upper files, only the repository's file applies. Permissions, secret protection, no push to `main` and draft-only PRs cannot be configured. To see what applies and where it comes from:

```bash
python ~/.config/opencode/scripts/show-settings.py --repo <path>
```

<details>
<summary>Every <code>.ai-framework.json</code> setting</summary>

| Key | Meaning | Set at | Default |
| --- | --- | --- | --- |
| `lint`, `format`, `test` | Commands run before a push; at least one is needed | repo | written by first-run |
| `diffBaseBranch` | The branch changes are compared with | repo | written by first-run when needed |
| `generatedDir` | Folder for generated files | repo | `.ai-framework` |
| `maxDiffLines` | Size limit of a branch | project, repo | 400 |
| `coverage.minChangedLines` | Minimum coverage of changed lines; 0 means none | project, repo | 90 |
| `reviewCycles` | Fixes of one finding before the orchestrator asks you | project, repo | 2 |
| `quickLane.maxFiles`, `quickLane.maxLines` | Limits of the quick lane | project, repo | 3, 60 |
| `xray.url`, `xray.watches` | Xray scan; waived while either is empty | project, repo | not set |
| `workItem.autoState` | Move a work item's state as the work moves | user, project, repo | `true` |

A project file for repositories that share a limit and a scan server:

```json
{
  "maxDiffLines": 600,
  "xray": { "url": "https://artifactory.<company>.co.il/", "watches": ["<watch name>"] }
}
```

A personal file that stops automatic work item changes:

```json
{ "workItem": { "autoState": false } }
```

</details>

## Project or framework: which wins

| Topic | Wins |
| --- | --- |
| Code style, patterns, architecture | **Your project's** skills and docs |
| Permissions, git, secrets | **The framework** |

Both are used together. To add yours, put the skill or doc in the project repository and run `/first-run` again: it lists them under `## Project skills and docs` in `stack.md`.

---

## Supported tools

| Tool                                   | How it's wired                                        |
| -------------------------------------- | ----------------------------------------------------- |
| **OpenCode** ← primary                 | `~/.config/opencode/` — global, works in every folder |
| **Claude Code**                        | `~/.claude/` — global, works in every folder          |
| **GitHub Copilot (VS Code)**           | `~/.../Code/User/settings.json` — global settings     |
| **GitHub Copilot (IntelliJ/WebStorm)** | `%LOCALAPPDATA%/github-copilot/` — global (Windows)   |
| **Gemini CLI**                         | `~/.gemini/` — global                                 |
| **Codex CLI**                          | `~/.codex/` — global                                  |

---

## How tool selection works

<details>
<summary>How setup detects and wires each tool</summary>

`setup.py` never asks you to choose a tool. It detects what's installed on your
machine and wires all of them simultaneously. Opening a project in OpenCode,
VS Code, or any other supported tool automatically picks up the framework.

**Detection — two signals per tool (either one is enough):**

| Tool             | Detected when                                                   |
| ---------------- | --------------------------------------------------------------- |
| OpenCode         | `opencode` on PATH **or** `~/.config/opencode/` exists          |
| Claude Code      | `claude` on PATH **or** `~/.claude/` exists                     |
| Copilot VS Code  | `code` on PATH **or** VS Code `settings.json` exists            |
| Copilot IntelliJ | `%LOCALAPPDATA%/github-copilot/intellij/` exists (Windows only) |
| Gemini CLI       | `gemini` on PATH **or** `~/.gemini/` exists                     |
| Codex CLI        | `codex` on PATH **or** `~/.codex/` exists                       |

**What gets wired per tool:**

- **OpenCode** — `opencode.json` (model + permissions), `AGENTS.md`, `agents/`,
  `skills/`, `commands/`, `hooks/` → `~/.config/opencode/`. Most complete wiring.
- **Claude Code** — `CLAUDE.md`, `AGENTS.md`, `agents/`, `skills/`, `commands/`,
  `hooks/` → `~/.claude/`. Full feature parity with OpenCode.
- **VS Code Copilot** — writes instruction file paths directly into VS Code's global
  `settings.json` (`codeGeneration.instructions` + `commitMessageGeneration.instructions`).
  No per-project step needed — active in every VS Code window immediately.
  The file is saved once as `settings.json.ai-framework.bak` before the first change; a file
  with comments is left untouched and the two settings are printed for you to add by hand.
- **IntelliJ/WebStorm Copilot** — `COPILOT.md`, `AGENTS.md`, `GIT_COMMIT.md`
  symlinked into the Copilot global config folder. Windows only.
- **Gemini CLI** — `GEMINI.md` (which `@imports AGENTS.md`) + `skills/` →
  `~/.gemini/`. Gemini's native skill discovery picks them up automatically.
- **Codex CLI** — `AGENTS.md` itself + `skills/`
  → `~/.codex/`.

**Which tool runs on a given session:**

Whichever tool you open — the framework is passive. Run `opencode` from a project
folder and OpenCode reads its config. Open VS Code and Copilot reads its instructions.
You switch tools; the framework follows.

**OpenCode as primary — why:**

OpenCode is the only tool that natively supports per-agent model overrides
(so `architect` uses GPT-6 Astra while `backend` uses Sonnet), global skill discovery,
slash commands (`/task`, `/review`), and lifecycle hooks. Claude Code supports
most of these too. VS Code Copilot and IntelliJ support instructions only —
no per-agent models, no slash commands, no hooks. For the full framework
capability, use OpenCode or Claude Code.

</details>

---

## Install

### Prerequisites

**Python 3.8+**

```bash
python --version    # must show 3.x.x
```

Download if needed: https://python.org/downloads

**Git**

```bash
git --version
```

Download if needed: https://git-scm.com/downloads

**At least one AI tool** — see options below.

---

### Step 1 — Clone the framework

```bash
# Mac / Linux
git clone https://github.com/b-asaf/ai-framework.git ~/ai-framework

# Windows
git clone https://github.com/b-asaf/ai-framework.git "%USERPROFILE%\ai-framework"
```

### Step 2 — Run setup

```bash
# Mac / Linux
cd ~/ai-framework
python setup.py

# Windows — no admin rights needed
cd "%USERPROFILE%\ai-framework"
python setup.py
```

That's it. No admin rights required. The script detects which tools are
installed and wires everything automatically — symlinks (or file copies,
if your machine can't symlink — see below), VS Code settings, and git hooks. Anything it can't do
itself (like setting `GITHUB_TOKEN`/`ADO_PAT`) is
listed clearly at the end under "Action required," with exact steps to fix it.

**Expected output:**

```
ai-framework setup
============================================
repo: /home/you/ai-framework

Detected tools:
     OpenCode          [PRIMARY]          found
     Claude Code                          not found
     Copilot VS Code                      found

Wiring symlinks...
  OK   ~/.config/opencode/opencode.json
  OK   ~/.config/opencode/AGENTS.md
  OK   ~/.config/opencode/agents
  OK   ~/.config/opencode/skills
  OK   ~/.config/opencode/commands
  OK   ~/.config/opencode/hooks

Wiring VS Code Copilot...
  OK   ~/.../Code/User/settings.json

Configuring git hooks...
  OK   git init.templateDir -> /home/you/ai-framework/hooks

Checking PR/MR provider setup...
  OK   scripts/open-draft-pr.py found — draft PR/MR opener is available
     GITHUB_TOKEN not set — only relevant if you work in GitHub repos.
     ADO_PAT not set — only relevant if you work in Azure DevOps repos.
     GitLab repos need no token here — draft MRs open via git push options.

Setup complete — 6 links wired and verified.

Open any project folder in OpenCode or VS Code — framework is active.
To update: cd ai-framework && git pull && python setup.py
To re-check tool status without changing anything: python setup.py --verify

============================================
Action required — none. Everything checked out.
```

If something needs your attention (e.g. a file-symlink problem, or your
machine can't create file symlinks), it's collected into a single
"Action required" block at the end instead of being buried mid-log —
each item includes exactly what to run or click. Re-check status anytime
without touching any files: `python setup.py --verify`.

### Step 3 — Open any project

```bash
cd ~/your-project
opencode          # or open VS Code in this folder
```

The framework activates automatically. No project-level setup needed.

---

## The folder for generated files

Everything the framework generates in a project (the populated project overview and the refactoring plan) lives in one folder: `.ai-framework/` at the repository root. To put it somewhere else, set `generatedDir` in the project's `.ai-framework.json` to a relative path written with forward slashes, for example `{"generatedDir": "docs/ai-framework"}`. The path may hold only letters, digits, spaces and `. _ - /`, with no `..` segment, and it must stay inside the repository; the runner refuses anything else and the agents stop and tell you.

Files that a tool reads only at a fixed place stay where they are: `.ai-framework.json` (also the home of the `generatedDir` key), `opencode.json`, `AGENTS.md`, `CLAUDE.md`, and the workspace-level `CONTEXT.md`, `CONTEXT-MAP.md` and `_opencode.json`.

There is no fallback to the old `docs/` location and no migration command. A project whose files are not in the folder makes the agents start the first-run analysis again, and the runner preflight fails with the path it looked in. To keep the files you already have, on a feature branch:

```bash
mkdir .ai-framework
git mv docs/project-overview .ai-framework/project-overview
git mv docs/refactoring-plan.md .ai-framework/refactoring-plan.md   # only if the file exists
```

## Install AI tools

<details>
<summary>Install commands for OpenCode, Copilot, Claude Code, Gemini and Codex</summary>

Install whichever tools you want. Re-run `python setup.py` after installing
any new tool — it will detect and wire it automatically.

### OpenCode (recommended — works with any AI provider)

```bash
curl -fsSL https://opencode.ai/install | bash
```

https://opencode.ai

### GitHub Copilot

Enable at https://github.com/settings/copilot, then install the extension:

- **VS Code:** `Ctrl+Shift+X` → search "GitHub Copilot" → Install
- **IntelliJ/WebStorm:** `File → Settings → Plugins` → search "GitHub Copilot" → Install

### Claude Code

```bash
# Mac / Linux
curl -fsSL https://claude.ai/install.sh | sh

# Windows (PowerShell as admin)
irm https://claude.ai/install.ps1 | iex
```

Requires a paid Claude subscription (Pro $20/mo or higher).

### Gemini CLI

```bash
npm install -g @google/gemini-cli    # requires Node.js 18+
```

Free tier available. https://nodejs.org for Node.js.

### Codex CLI (OpenAI)

```bash
# Mac / Linux
curl -fsSL https://chatgpt.com/codex/install.sh | sh

# Windows (PowerShell as admin)
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"
```

Requires ChatGPT Plus/Pro or an OpenAI API key.

</details>

---

## Versioning and branches

`main` is the only long-lived branch. Changes are made on short-lived branches
(`feat/`, `fix/`, `chore/`, `refactor/`, `docs/`, `hotfix/`, `release/`) and merged to
`main` through a pull request (merge commit). `CHANGELOG.md` lists what changed; the
version is `FRAMEWORK_VERSION` in `setup.py`. To update an install, see
[Keep up to date](#keep-up-to-date).

## Keep up to date

```bash
cd ~/ai-framework    # or %USERPROFILE%\ai-framework on Windows
git pull
```

Symlinks update automatically — no need to re-run setup after pulling.

---

## Usage per agent

`python tools/usage.py` prints tokens, cost and duration by role and model, from the run records of the headless runner. Interactive sessions are not included.

---

## Is it working? — 6 steps

<details>
<summary>Six checks to run after setup</summary>

Run these after setup to confirm the framework is active. (These are
independent verification steps for confirming your *install* — not the
same numbering as the workflow "Check 1"/"Check 2"/"Check 4" that AGENTS.md
and `commands/task.md` refer to; Step 2 below actually asks the tool to
recite those.)

**Step 1 — Wiring looks correct**

Re-run setup to verify:

```bash
python setup.py
```

All installed tools should show `OK` lines. No `FAIL` lines.

**Step 2 — Tool reads the instructions**

Open OpenCode (or Copilot Chat in VS Code) in any project folder and ask:

> "Read your instructions and tell me what Check 1 and Check 2 are."

✅ Pass: it describes the first-run project scan and the branch guard.
❌ Fail: it says it has no instructions — re-run `python setup.py` and restart the tool.

**Step 3 — First-run fires on a new project**

Open a project that has never used this framework and say:

> "Start a new task."

✅ Pass: the tool asks to run a first-time project scan before doing anything.
❌ Fail: it skips straight to the task — skills are not wired correctly.

**Step 4 — Branch guard fires**

Ask your tool:

> "Add a new endpoint to the API."

✅ Pass: it creates the branch automatically and tells you the name it used.
❌ Fail: it starts writing files with no branch created first.

**Step 5 — Skills loading**

Ask your tool:

> "Which skills did you load for this task and why?"

✅ Pass: it lists specific skills (`pattern-enforcement`, `code-standards`, `tdd`, etc.).
❌ Fail: it says it has no skills — verify the skills symlink exists.

**Step 6 — The push gate is actually enforced, not just instructed**

This is the one step that doesn't involve the AI tool at all — it confirms `build-verify` is a real git hook, not just an instruction an agent could skip.

```bash
cat .git/hooks/pre-push   # should be the framework launcher: it calls execution/verification/hook.py
cat .ai-framework.json    # should exist after first-run analysis, with at least one real lint, format or test command (an empty one is skipped)
```

Then try pushing a commit that deliberately fails lint (or temporarily set `"test": "exit 1"` in `.ai-framework.json`) and run `git push`.

✅ Pass: the push is blocked with `ERROR: build-verify failed - push blocked.`, independent of whether any agent is even running.
❌ Fail: the push succeeds — `.git/hooks/pre-push` is stale. Run `python <ai-framework>/setup.py --install-hooks <project>` (an existing hook is saved as `.bak`).

</details>

---

## Working with it

**Your project's own skills and docs** are used with the framework's. First-run lists them in `stack.md`; run `/first-run` again after adding one. The project wins on code style, patterns and architecture; the framework wins on permissions, git and secrets.

Treat the agents as a team and stay involved at the checkpoints.

- **State the problem precisely.** Name the screen or endpoint, what happens, what should happen and since when. "Fix the export bug" costs several rounds of questions.
- **Spec:** check every acceptance criterion and the "out of scope" list.
- **Design:** question the trade-offs, and reject a bad pattern here, not in the diff. Answer the grill questions honestly.
- **Diff and draft PR:** it should match the spec, hold one concern and touch no unrelated file. Marking it ready for review is yours.
- **Mistakes:** say what is wrong and let the flow run again. A fix by hand skips review and tests.
- **One task per session**, and one PR at a time.

---

## Everything you can trigger manually

Most of the framework runs automatically (see [Agent and skill trigger
reference](#agent-and-skill-trigger-reference) below for the full automatic
list). This section is the opposite view: everything **you** have to ask for
by name, in one place, so nothing manual gets lost in the automatic tables.

**Slash commands** (type `/` in OpenCode/Claude Code, or ask in plain English):

| Command      | What it does                                                                                         |
| ------------ | ---------------------------------------------------------------------------------------------------- |
| `/task`      | Start a new task — runs Check 1/2, then product-manager → architect → plan-reviewer → implementation |
| `/quick`     | Quick lane for a small change you declare yourself: no spec or plan, review, QA and gate still run    |
| `/oversize`  | Approve a branch that is over the line limit, as one PR or split (only you can declare it)           |
| `/review`    | Full post-implementation pipeline on the current branch — code-reviewer, qa, gatekeeper              |
| `/first-run` | Manually re-run first-run analysis (project-overview is stale)                        |
| `/retro`     | Propose fixes after a hard session, and record your answer to each review finding                    |
| `/handoff`   | Compact the session — saves a handoff doc, appends to `docs/session-summary.md`                      |

**Running `/quick` - the quick lane for a small change you decide is small:**

`/quick <description>` is declared by you only. The framework never picks it for you and never offers it as a shortcut. The text after the command is the whole spec, so there is no `@product-manager`, no spec grill, no `@architect`, no `@plan-reviewer` and no PR breakdown. Review, QA and the gatekeeper still run.

1. Start from a clean working tree. On the base branch a `fix/` or `chore/` branch is created for you; on any other branch the work stays on the current branch and nothing is asked (Check 2 in `AGENTS.md`). `scripts/quick-lane-check.py --start` must say `STATUS: OK`.
2. The orchestrator states the plan in two lines and routes to one implementation agent. It does not wait for approval.
3. `scripts/quick-lane-check.py` measures the change. More than 3 files, more than 60 changed lines, or a change to a dependency manifest, a lockfile or `.ai-framework.json` ends the lane: the orchestrator stops, says "This is no longer a quick fix", and offers `/task` or stopping. It never trims the change to fit.
4. Review, QA and the gatekeeper run as in the regular lane. The commit gets a second paragraph, `Lane: quick`, and the PR is opened as a draft through `scripts/open-draft-pr.py`.

Use `/task` for anything that needs a spec or touches dependencies.

**Retry cap:** when one review, test or gate finding is still open after `reviewCycles` fixes (in `.ai-framework.json`, default 2), the orchestrator stops and asks you.

**Running `/oversize` - approving a branch that is over the line limit:**

A branch stays under `maxDiffLines` in `.ai-framework.json` (default 400; change the number there if 400 is wrong for a project), and the pre-push gate blocks a bigger one. When you decide that one branch is justified, type `/oversize <reason>`. Only you declare it: no agent offers it or writes the approval for you.

1. The orchestrator measures the branch with `scripts/diff-size-check.py`, which uses the same count as the gate, and tells you the lines and the limit. If the branch is not over, it stops.
2. It asks whether to continue as one PR or split.
3. Split: the architect proposes the PR breakdown for the work on the branch and the orchestrator stops. Nothing in git changes; you split the commits and start the first PR of the table.
4. One PR: the orchestrator adds an empty commit whose message carries `Diff-Size-Approved: <lines> <reason>` and runs the push script again. The push passes up to that number and is blocked again if the branch grows past it. `git log --grep "Diff-Size-Approved"` lists every approved exception.

`SKIP_DIFF_SIZE_CHECK=1 git push` stays your own emergency switch, and it is not logged. The quick-lane limits (3 files, 60 lines) are not changed by `/oversize`.

**The code graph:** `first-run` builds a graph of each repository's code with graphify (`scripts/graph.py build`: code only, no API key, no cost). It lives in `<generated folder>/graphify/`, which gets its own `.gitignore` so staging never picks it up. The orchestrator runs `scripts/graph.py update` at the start of a task, and the architect, the code-reviewer and the implementation agents query it (`query`, `path`, `explain`) through the `code-graph` skill. The framework does not use graphify's git hooks or its installers (they write a `.gitattributes`, a second graph at the repository root, and sections of `AGENTS.md` and `CLAUDE.md`). `python setup.py` installs the graphify CLI with `uv tool install graphifyy`, and `--verify` reports it.

**Git host access:** `first-run` runs `scripts/provider-access.py check` for each repository. It finds the provider (GitHub, GitLab, Azure DevOps) from the `origin` remote, or from a URL you put in the prompt (only the remote's host or `github.com`, `dev.azure.com`, `*.visualstudio.com` and `gitlab.com` are accepted), reads your token from an environment variable (`GITHUB_TOKEN` or `GH_TOKEN`; `ADO_PAT` or `AZURE_DEVOPS_EXT_PAT`; `GITLAB_TOKEN`) and makes one read-only call to prove it works. It never prints the token and never asks for it in the chat: if the variable is missing, first-run tells you its name, the scopes to give the token and how to set it in your own terminal, and you restart OpenCode. The check writes nothing on the git host. Commenting on another pull request is a separate script, `scripts/provider-write.py comment`, that always asks you first (OpenCode prompts before it runs): the text is a file, `--dry-run` shows it without sending anything, and today it works for Azure DevOps only. The same holds for work items: `scripts/provider-access.py workitem --id N` reads the title, description and acceptance criteria of one item (no prompt; people and comments are not printed), and `scripts/provider-write.py workitem set-state` changes its state only after you approve the prompt, and only to a state that the item's own type has. When your prompt names a work item, the orchestrator reads it before the spec.

**Xray scan (optional):** add to a repo or project `.ai-framework.json` ([levels](#settings-levels)), then run `jf c add` once on your machine for the same url:

```json
"xray": { "url": "https://artifactory.<company>.co.il/", "watches": ["<watch name>"] }
```

The gatekeeper scans when a PR changes dependencies. With any field empty or missing the scan is waived. Once both are filled, a scan that cannot run fails the gate.

**Running `/retro` - learning from a session:**

It is manual: no hook or agent runs it, so run it at the end of a session that was harder than it should have been, or after a review whose findings you want recorded. Type `/retro` in that session. It runs as `build`.

1. It asks what you did with each review finding (`fixed`, `wrong`, `intentional`, `not-worth-it`) and whether the review missed a bug, and appends your answers to `review-feedback.md` in the folder for generated files. Nothing reads that file automatically yet.
2. It asks what went wrong and lists at most five fixes, each tied to a moment in the session: a check first, then a reviewer rule, a pointer to a file, or an instruction to delete.
3. You pick. Apart from the feedback log, nothing changes before that. A `project` fix goes through a normal task. A `framework` fix comes as a note without project details, which you take to this repository yourself.

**Running `/review` — no arguments, no separate setup:**

1. `git checkout` your **feature branch** (the source branch — not `main`). The command reviews "the current branch," so it needs to be the one with your changes checked out.
2. Commit locally first, even if you haven't pushed. `code-reviewer` reads the diff via `git diff`, and an uncommitted working tree is not a reliable diff source.
3. Type `/review` — no branch names, no flags. It diffs your current branch against the repo's base branch (`origin/HEAD`, else `main`, else `master`) automatically.
4. Same session as your implementation or a brand-new one both work — git state lives on disk, not in the conversation. For a long/noisy implementation session, a fresh session (or `/handoff` first) keeps the review's context cleaner and cheaper.
5. Read the verdict: **PASS** or **FAIL**. Findings are grouped **by file, then by line** — read it like inline PR comments rather than a flat list.

Runs entirely on your existing Claude Code/OpenCode session — no API key, no CI, no separate account.

**Reviewing someone else's pushed branch:** works the same way — pull it locally first, then run `/review` exactly as above. It doesn't matter whose branch it is; the diff is always taken against the base branch, not against your own history.

```bash
git fetch origin
git checkout -b their-branch origin/their-branch   # or: git checkout their-branch, if already tracked
/review
```

Make sure your own working tree is clean first so nothing of yours leaks into their diff.

**Agents you trigger** (say what you want — no slash command needed):

| Agent                     | Say                    | What it does                                                                                |
| ------------------------- | ---------------------- | ------------------------------------------------------------------------------------------- |
| `web-research-specialist` | "Search the web for X" | External research — Rule 12 means it never fires on its own, always needs your confirmation |

**Skills you trigger:** see the [human-invoked skills table](#skills--you-trigger-human-invoked) — `excalidraw-sequence-diagram`, `improve-codebase-architecture`, `caveman`, `handoff`, `zoom-out`, `repo-topology`; for the first-run scan use the `/first-run` command (it loads `first-run-analysis`).

**Standalone CLI tools** (run from your terminal, not through the agent):

| Tool                       | Run                                                                                | What it does                                                                                              |
| -------------------------- | ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Setup health check         | `python setup.py --verify`                                                         | Read-only — prints what still needs attention without changing anything                                   |

---

## Repo structure

<details>
<summary>Folder by folder</summary>

```
AGENTS.md                   ← behavior rules (14 rules, XML-tagged) — every tool reads this
opencode.json               ← OpenCode global config (permission rules; models come from `execution/routing.json`)
setup.py                    ← run once per machine: links the framework into your tools and sets up the git hooks (`--verify` checks it)

agents/                     ← 15 agent definitions (models are set in `execution/profiles/default.json`)
skills/                     ← skill folders (most have a ## Quick reference section)
commands/                   ← slash commands (/task, /quick, /oversize, /review, /first-run, /retro, /handoff)
hooks/                      ← git hooks (commit-msg and pre-push are one launcher over execution/verification/hook.py — copied into new repos via git init.templateDir; `python setup.py --install-hooks <repo>` installs them in an existing repo)
scripts/                    ← helpers that run during a task, called by agents, hooks and gates (git-context.py, static-analysis.py, quick-lane-check.py, diff-size-check.py, build-verify.py, graph.py, open-draft-pr.py); linked into your tool config folders by setup.py
tools/                      ← maintainer tooling, not linked into any tool: validate_framework.py, generate_routing.py, usage.py (run record report), check_names.py (names guard), and lib/ (shared code that the validator and the runner import)
execution/                  ← work that code runs and checks: runner/ (headless agent runs and benchmarks), verification/ (the pre-push gate), profiles/, policy.json and routing.json (which model runs which role), schemas/
tests/                      ← the unittest suite (`python -m unittest`) and the benchmark evidence in tests/bench/

instructions/
  CLAUDE.md                 ← Claude Code additions
  COPILOT.md                ← GitHub Copilot (VS Code + IntelliJ)
  GEMINI.md                 ← Gemini CLI wrapper (@imports AGENTS.md)
  GIT_COMMIT.md             ← commit message guidelines

.ai-framework/              ← the framework's own generated files, as in every project that uses it: project-overview/ and refactoring-plan.md (see "The folder for generated files")

docs/
  decisions/                ← one record per decision (DEC-001 and on) with its context and reasoning
  improvement-plan.md       ← the changes planned after 2.0.0
  archive/                  ← finished working documents
```

**`scripts/` and `tools/` are different on purpose (DEC-024).** `scripts/` holds helpers that run during a task: agents, hooks and gates call them by path, and `setup.py` links the folder into your tool config folders. `tools/` is for whoever maintains the framework: the validator, the routing generator, the run record report, the names guard and their shared code. It is not linked into any tool and agents do not call it; the runner in `execution/` imports `tools/lib`. A test (`tests/test_readme_folders.py`) fails when a top-level folder is missing from the block above.

**Agent model assignments:**

Models are set per agent in `execution/profiles/default.json`, the only routing source.
To change one, edit the profile, run `python tools/generate_routing.py`, then
`python setup.py --verify`.

> **Validation rule:** model family is used for independence checks. The
> implementation agents use Claude, while `code-reviewer` and `qa` use GPT;
> `plan-reviewer` uses Claude because the architect uses GPT-6
> Astra. Provider differences alone do not establish independence.

> **Note:** lint/security scanning runs as Stage 1 of `code-reviewer`, avoiding
> a separate linter agent and an additional LLM hop.

</details>

---

## Agent and skill trigger reference

<details>
<summary>Which agents and skills fire, and when</summary>

Understanding what fires automatically vs what you control is important for working
with the framework efficiently. Everything listed as automatic happens without any
action from you — just open a project and start a task.

### Agents

| Agent                                        | Trigger                     | When                                                                                      |
| -------------------------------------------- | --------------------------- | ----------------------------------------------------------------------------------------- |
| `orchestrator`                               | **Automatic**               | Entry point — fires on every task                                                         |
| `product-manager`                            | **Automatic**               | Orchestrator routes here on every task start                                              |
| `architect`                                  | **Automatic**               | After spec is confirmed by developer                                                      |
| `plan-reviewer`                              | **Automatic**               | After every HLD — before any implementation                                               |
| `backend` / `frontend` / `ui` / `db` / `api` | **Automatic**               | Orchestrator routes based on task scope                                                   |
| `code-reviewer`                              | **Automatic**               | After every implementation step (lints, scans, then reviews)                              |
| `qa`                                         | **Automatic**               | After code review passes                                                                  |
| `gatekeeper`                                 | **Automatic**               | Final gate before every handoff                                                           |
| `frontend-error-fixer`                       | **Automatic** (conditional) | Only when a frontend error is present                                                     |
| `web-research-specialist`                    | **You trigger**             | Rule 12 (isolated environment) — ask the orchestrator "search the web for X?" and confirm |

### Skills — always-load (fire on every task)

| Skill                           | Who loads it                          |
| ------------------------------- | ------------------------------------- |
| `agent-guidelines`              | Every agent                           |
| `project-overview/stack.md` | Every agent                           |
| `code-standards`                | Implementation agents + code-reviewer |
| `static-code-analysis`          | code-reviewer (as precheck)           |

### Skills — automatic conditional (fire when conditions are met)

| Skill                        | Condition                                                                                                                                                                                |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `first-run-analysis`         | `stack.md` is missing or empty                                                                                                                                          |
| `zoom-out`                   | First session on a project (after first-run) or long gap between sessions                                                                                                                |
| `repo-topology`              | During first-run analysis or any cross-service task                                                                                                                                      |
| `build-verify`               | Loaded by `backend`, `frontend`, `frontend-error-fixer`, `api`, `db`, `ui` — always runs before any of them declares work done, not conditional                                          |
| `diagnose`                   | Task type is a bug fix                                                                                                                                                                   |
| `tdd`                        | Writing code for a feature or fix                                                                                                                                                        |
| `grill-me`                   | Requirements or design are ambiguous                                                                                                                                                     |
| `pattern-enforcement`        | Writing any file in a new domain or module                                                                                                                                               |
| `third-party-policy`         | Any dependency is being added, removed, or updated                                                                                                                                       |
| `atomic-changes`             | Any task involving a PR breakdown                                                                                                                                                        |
| `branching-policy`           | Any task that writes files                                                                                                                                                               |
| `localization`               | Task involves UI text, strings, or CSS layout                                                                                                                                            |
| `api-contracts`              | API contract or 3rd party integration work                                                                                                                                               |
| `db-patterns`                | Database work detected                                                                                                                                                                   |
| `domain-model`               | Unfamiliar domain terminology encountered                                                                                                                                                |
| `documentation`              | After changes that affect architecture or API                                                                                                                                            |
| `git-hooks`                  | During first-run analysis                                                                                                                                                                |
| `code-standards` references  | code-reviewer reads the ones that match the files in the diff |
| `platform-guard`             | Capacitor project + React-vs-native decision needed                                                                                                                                      |
| `capacitor-bridge`           | Capacitor plugin or platform-specific code in diff                                                                                                                                       |
| `readability-cognitive-load` | Any implementation or review task                                                                                                                                                        |
| `linting-tools`              | code-reviewer                                                                                                                            |
| `testing-strategy`           | qa                                                                                                                                       |
| `xray-scanning`              | gatekeeper                                                                                                                               |

### Skills — auto-triggered by context budget (Rule 14)

These fire automatically when session length exceeds thresholds —
no action needed from you:

| Skill     | Threshold                                                  |
| --------- | ---------------------------------------------------------- |
| `caveman` | > 8 orchestrator responses OR any response > ~3,000 tokens |
| `handoff` | Same — fires together with `caveman`                       |

### Skills — you trigger (human-invoked)

These only fire when you explicitly ask for them.
Use them as slash commands (`/` prefix in OpenCode/Claude Code)
or by telling the orchestrator directly:

| Skill / Command                   | How to invoke                                | What it does                                                                          |
| --------------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------- |
| `excalidraw-sequence-diagram`     | "Draw a sequence diagram for X"              | Creates Excalidraw JSON for service flows                                             |
| `improve-codebase-architecture`   | "Review the architecture" or `/arch-review`  | Finds shallow-to-deep module opportunities                                            |
| `web-research-specialist` (agent) | "Search the web for X"                       | External research — requires your explicit confirmation (Rule 12)                     |
| `caveman`                         | "Be brief" / "caveman mode"                  | Compressed output — also fires automatically at budget threshold                      |
| `handoff`                         | "Handoff" / `/handoff`                       | Session compact — also fires automatically at budget threshold                        |
| `zoom-out`                        | "Zoom out" / "orient me"                     | Orientation map — also fires automatically on first session                           |
| `first-run-analysis`              | "Re-scan the project" or `/first-run`                        | Manual refresh of project-overview (auto-fires when `stack.md` is missing)                            |
| `repo-topology`                   | "Detect the topology"                        | Manual topology re-detection (auto-fires during first-run)                            |

</details>

---

## Common problems

Open the group that matches what you see.

<details>
<summary>Permissions and commands</summary>

| Problem                                                          | Fix                                                                                                                                                                                                                                                                                                          |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A command you expected to run asks first, or is denied | The rules are in `opencode.json` and the agent's front matter; the last match wins. "Allow always" lasts until restart and overrides denies, and on an edit prompt it allows every edit |
| A headless run fails on a permission | Nobody can answer a prompt there, so it is rejected. Allow the command in the role's rules, or run it in a session |
| On Windows, `--verify` says OpenCode does not use Git Bash | Run `python setup.py`, then restart OpenCode. With PowerShell some commands run unchecked (DEC-044) |
| `lizard`, `jscpd` or `graphify` is missing | Run `python setup.py --verify`; it names the missing tool and how to install it |
| `python: command not found`                                      | Try `python3 setup.py` instead                                                                                                                                                                                                                                                                               |

</details>

<details>
<summary>Push and pull requests</summary>

| Problem                                                          | Fix                                                                                                                                                                                                                                                                                                          |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Draft PR/MR didn't open automatically (push succeeded)           | Read the script's `STATUS:`/`REASON:` lines. GitHub needs `$env:GITHUB_TOKEN`, Azure DevOps needs `$env:ADO_PAT` (GitLab needs neither). Self-hosted host not recognized? Run once per repo: `git config ai-framework.provider <github\|gitlab\|ado>`. Without a token the branch is still pushed and you get a direct link to open the PR/MR yourself — see the `pr-provider` skill |

</details>

<details>
<summary>Setup, updates and tools that do not pick up the framework</summary>

| Problem                                                          | Fix                                                                                                                                                                                                                                                                                                          |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `WinError 1314` / `Permission denied` on file symlinks (Windows) | Setup doesn't need admin rights or Developer Mode — it auto-falls back to copying those files instead. This just means they won't auto-update on `git pull`; re-run `python setup.py` after pulling, or ask IT to enable Developer Mode (`Settings → System → For developers`) for live-linked files instead |
| After `git pull` files seem stale (Windows copy mode)            | Re-run `python setup.py` — copies don't auto-update like symlinks. Run `python setup.py --verify` anytime to check without changing anything                                                                                                                                                                 |
| Not sure what still needs attention                              | Run `python setup.py --verify` — prints a read-only "Action required" summary, nothing is changed                                                                                                                                                                                                            |
| Tool shows "not found" but is installed                          | Restart your terminal (PATH needs to refresh), then re-run setup                                                                                                                                                                                                                                             |
| VS Code Copilot has no instructions                              | Re-run `python setup.py` — it updates `settings.json` automatically                                                                                                                                                                                                                                          |
| Skills not loading                                               | Verify `~/.config/opencode/skills` or `~/.claude/skills` exists                                                                                                                                                                                                                                              |
| Git hooks not firing                                             | Run `python <ai-framework>/setup.py --install-hooks <repo>` (git init never overwrites an existing hook)                                                                                                                                                                                                                                                   |

</details>
