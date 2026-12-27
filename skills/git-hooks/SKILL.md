---
name: git-hooks
description: Git hook setup and enforcement. Detects hook managers (husky, lefthook, pre-commit), installs hooks, or falls back to plain shell scripts. Loaded by orchestrator during first-run analysis.
---

## Quick reference

- **Two hooks:** `commit-msg` (conventional commits), `pre-push` (runs the Python push gate; protecting branches is the git host's job) — applies to both repos (`<name>-be` and `<name>-fe`)
- **Detection order:** husky → lefthook → pre-commit → plain shell scripts
- **Plain-script fallback:** scripts live in ai-framework's own `hooks/` folder, not a copy in this skill. If `setup.py` has been run on this machine, they're already wired automatically via git's `init.templateDir` — nothing to do. Otherwise, one-off: `python <ai-framework>/setup.py --install-hooks <repo>`
- **After detecting:** tell developer which manager was found and how to install (see `references/manager-installation.md`)
- **Husky, lefthook or any `core.hooksPath` repo:** the framework's push gate does not run there, and that is the project's own choice (DEC-032). The framework writes and edits no hook-manager files and does not ask the developer to change them.
- **If not installed:** say so once (in the first-run summary), record it under `## Git hooks`, and do not repeat it at every handoff. Wording — "⚠️ Git hooks not installed in [repo]. The commit-message rule and the push gate are not enforced."

## Orchestrator responsibilities
1. Detect hook manager per repo (see Detection order above)
2. Instruct developer to install using the right method (`references/manager-installation.md`)
3. Instruct developer to run verification steps (same file)
4. Record in `project-overview` under `## Git hooks`
5. If not installed, say so once and record it; do not repeat it at every handoff (see Quick reference)