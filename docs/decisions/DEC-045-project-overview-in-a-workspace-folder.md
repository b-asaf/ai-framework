# DEC-045 — The project overview is found in a workspace folder

**Date:** 2026-12-25
**Status:** accepted

## Context
In a session started in a parent folder, agents reported that `project-overview/stack.md` did not exist although each repo had one. Check 1 looked at "the repository root", and the parent folder is not a repository. That the agents' search skipped the hidden folder is inferred.

## Options considered
- Generate an overview for the parent folder: a second copy that goes stale.
- Say in Check 1 which repo is meant and to read the file by its path (chosen).

## Decision
`AGENTS.md` Check 1 covers workspace folders, and the orchestrator passes each agent the overview folder's full path.

## Reasoning
1. Agent instructions: which repo applies depends on the task.
2. Trade-off: a few more lines that every agent loads.
3. Cheaper way: none found.
4. The developer no longer has to point agents to the overview.

## Consequences
Not tested by code. A run from a parent folder has to confirm it.
