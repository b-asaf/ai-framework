# DEC-057 — `/retro`, and the orchestrator as default agent

**Date:** 2026-12-27
**Status:** accepted

## Context
Nothing fed what went wrong in a session, or the developer's answer to a review finding, back into the framework. OpenCode started in Build unless the developer switched.

## Options considered
- Change instructions automatically after each session.
- A command the developer runs, which only proposes (chosen).

## Decision
`/retro` proposes fixes, checks before prose, and logs the answer to each finding in the project's folder for generated files. `default_agent` is `orchestrator`. `/first-run`, `/handoff` and `/retro` run as `build`, because the orchestrator cannot edit files.

## Reasoning
1. A command file, no new skill or script.
2. Trade-off: it learns only when the developer runs it, and past sessions are not read yet.
3. Cheaper way: a note by hand, which gets forgotten.
4. The feedback log can later show which review rules are noise.

## Consequences
Framework proposals travel by hand, so no project detail enters the public repository on its own.
