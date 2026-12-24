# DEC-044 — OpenCode uses Git Bash on Windows

**Date:** 2026-12-24
**Status:** accepted

## Context
With PowerShell, OpenCode 1.19.3 ran `git checkout -- <file>` although the rules deny it, and an uncommitted change was lost. Its PowerShell parser finds no command in a line with a bare `--`, so no rule is checked. In a chain, only the other commands are checked.

## Options considered
- Add more deny rules: they are never reached.
- A plugin that blocks `--`: more code, and it blocks ordinary git commands.
- Run commands with Git Bash, whose parser reads these lines (chosen).

## Decision
`setup.py` sets `shell` to Git's `bash.exe` in the machine-local `~/.config/opencode/opencode.jsonc`. `--verify` reports when it is missing. Another shell already set there is kept and reported.

## Reasoning
1. Deterministic: configuration.
2. Trade-off: agents write bash syntax on Windows, and each machine needs `setup.py` once.
3. Cheaper way: a hand-written config, which a new machine would miss.
4. The developer gets permission checks for commands with `--`.

## Consequences
A project config can still set another shell. "Allow always" still overrides denies until restart; on an edit prompt it allows every edit.
