# DEC-041 — The orchestrator picks the repository in a workspace folder

**Date:** 2026-12-24
**Status:** accepted

## Context
The developer works from a parent folder that holds several repositories and wants the framework to decide where a change belongs. The routing text did not say how to run commands in a sub-repository, and one reference file asked the developer to create the branches.

## Options considered
- Allow `git -C` reads and writes: needs more permission rules, which are hard to keep narrow.
- Change folder with `cd`: chained commands, each part checked on its own.
- Set the bash tool's `workdir` to the repository (chosen): the command and its permission rules stay the same.

## Decision
`agents/orchestrator.md` gets a section for workspace folders: pick the repositories before any branch, run commands with `workdir`, pass the folder to every agent, one branch and PR per repository. `cross-service-tasks.md` no longer asks the developer to create branches.

## Reasoning
1. Agent: choosing the repository needs judgment about the spec and the code.
2. Trade-off: a wrong choice creates a branch in the wrong repository. The orchestrator states each choice and its reason, and asks when more than one is plausible.
3. Cheaper way: the developer opens one repository at a time, which is what this removes.
4. The developer can start a task from the parent folder.

## Consequences
The routing applies to the orchestrator only, so it has to be selected. Making it the default agent is a separate change.
