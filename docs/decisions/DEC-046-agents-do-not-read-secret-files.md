# DEC-046 — Agents do not read secret files

**Date:** 2026-12-25
**Status:** accepted

## Context
Edits to secret files were denied, but no rule covered reading them, and no instruction told agents to leave them alone.

## Options considered
- Instruction only: nothing enforces it.
- `read` denies plus an instruction (chosen).

## Decision
`opencode.json` denies the `read` tool on the secret files that `edit` denies (`.git` folders excepted), and `AGENTS.md` forbids reading, printing or storing them.

## Reasoning
1. Deterministic for the read tool; agent instruction for everything else.
2. Trade-off: an agent cannot check a `.env` value; `.env.example` stays readable.
3. Cheaper way: none.
4. The developer can rely on the read tool not opening these files.

## Consequences
Search and shell commands can still show such a file. Files such as `application.yml` are not covered, because backend work needs them.
