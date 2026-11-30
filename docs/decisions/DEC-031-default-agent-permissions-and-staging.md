# DEC-031 — Permissions of the default agent for first-run, and staging by path

**Status:** Accepted
**Date:** 2026-11-28

## Context

- A first session in a project through OpenCode Desktop showed 11 permission prompts. The agent selector showed `Build`, OpenCode's built-in default agent. It is not one of the framework's agents, so only the global `opencode.json` applies to it (resolved rules from `opencode debug agent build`, no model call).
- That file had the bash catch-all `ask`, `edit: ask` and no rule for the helper scripts or the framework folder. The helper scripts were allowed only for the orchestrator and the reviewers. Reads of `D:\ai-framework\...` count as outside the project because the skills folder is a link, and `external_directory` defaults to `ask`.
- The orchestrator cannot run first-run: it has `edit: deny` and `write: deny`. `commands/first-run.md` therefore stays without an `agent:` line.
- The model chose PowerShell cmdlets for reading and creating files by itself (`Get-Content`, `Get-ChildItem`, `New-Item`); no framework text asks for them.
- Check 4 ran `git add .`. In bta-backend two untracked files at the repository root (a binary and a signing keystore) would have gone into the commit. The developer handles key files by hand and per repository.
- Test method (2026-11-28): `opencode debug` redirected with `XDG_CONFIG_HOME` is not isolated when the current folder has its own `opencode.json`. A plain string there (`"edit": "ask"`) replaces a map from the global file, so the first runs showed no `edit` map. Run from an empty folder, the throwaway config resolved as written.

## Options considered

- **A: run first-run under the orchestrator.** Rejected: it cannot write.
- **B: allow every shell command and every edit for the default agent.** Rejected: it removes the human check for the project's commands file and for any shell command.
- **C: allow exactly what first-run needs in the global config.** Chosen.

## Decision

1. The global `opencode.json` allows, after the catch-alls: `python *scripts*git-context.py*` and `python *scripts*graph.py*` (and `python3`); edits of `*.ai-framework/*` (and its backslash form), `*CONTEXT.md` and `*_opencode.json`; and `external_directory` for `*ai-framework*`.
2. `.ai-framework.json` still asks once per project: its commands run on every push, so the developer reviews them.
3. AGENTS.md rule 1 tells agents to prefer `read`, `glob`, `grep`, `write` and `edit` over shell commands. Amended after the first bta-frontend session: the model still ran 12 PowerShell commands, so the read-only cmdlets `Get-ChildItem`, `Test-Path`, `Get-Content`, `Select-String`, `Select-Object`, `Write-Output` and `Out-Null`, and `New-Item -ItemType Directory`, are allowed too. `Get-Content` and `Select-String` on `.env` files are denied. Every other shell command still asks, and `external_directory` allows the framework's link folder `~/.config/opencode`.
4. Check 4 and Step 10 stage the files of the PR by path (`git add <files>`), never `.` or `-A`; the orchestrator's allow line is `git add *`. A file that does not belong to the PR stays out and is mentioned. The framework adds no check for key files (the developer's decision).

## Reasoning

1. **Agent or deterministic?** The permission rules are deterministic config. The staging rule is text, because a permission pattern cannot tell `git add file` from `git add -A`.
2. **Trade-off.** An implementer whose own rule is `edit: "*": allow` can now also edit framework files through the allowed external folder. Before, the prompt stopped it. A global deny cannot help, because agent rules come after it. `*ai-framework*` also matches the `ai-framework-new` worktree. A project with its own `generatedDir` still gets prompts for that folder.
3. **Cheaper way?** One config file, no code.
4. **Not proven.** The resolved rules show the patterns, not how OpenCode matches a Windows path with backslashes, so both the slash and the backslash form of the generated-folder pattern are present. The next real session shows whether a prompt remains; its screenshot names the exact path to add.

## Consequences

- Trade-off of the cmdlet allows: `Get-Content` and `Select-String` read files anywhere without the `external_directory` check (inferred); only `.env` files are denied. A prompt injection could use them to read a secret outside the project. It keeps first-run free of prompts. Amended 2026-11-30: once the tokens of DEC-033 are set in the environment, those cmdlets could print them (`Get-Content env:ADO_PAT`, `Get-ChildItem HKCU:\Environment`, `Write-Output (Get-Content .env)`), so the last rules of the bash block deny `.env` reads inside any command, `env:`, `HKCU:` and `HKLM:` paths and `GetEnvironmentVariable`. Not verified: whether OpenCode matches patterns case-insensitively (three spellings are listed), and commands nested in other commands. Permissions are a guardrail against model mistakes, not a security boundary: an allowed command can be abused, so the token scopes and expiry stay the real limit.
- After pulling, restart OpenCode. The global config is a link into the framework folder, so nothing else is needed.
- Evidence: `tests/test_permission_text.py` and `tests/test_opencode_config.py`.
- Husky repositories (the framework gate does not run there) are a separate decision.
