# DEC-066 — Settings at three levels

**Date:** 2027-01-02
**Status:** accepted

## Context
Settings existed per repository only. Repositories of one workspace repeated them, and a personal preference had no place.

## Options considered
- Any key at any level.
- A fixed list of keys per upper level (chosen).

## Decision
Repo, then project (the nearest folder above), then user. The closest level naming a key wins. A user file sets preferences only; commands and the diff base stay per repo. An unreadable file blocks.

## Reasoning
1. One lookup, used by the gate, the scripts and the orchestrator.
2. Trade-off: a result can depend on a file outside the repository, so CI or a colleague may get another one. `show-settings.py` names the source.
3. Cheaper way: copy the values into each repository.
4. New settings say their levels in one list.

## Consequences
`first-run` still writes the repo file only. Secret scanning and the worktree folder add their keys later.
