---
name: handoff
description: Compacts the current session into a handoff document and appends to docs/session-summary.md. Loaded when a session is getting long, switching context or ending work mid-task, and automatically at the context budget threshold (AGENTS.md rule 14).
---

## Quick reference

**Two outputs:** `.handoff-[task-slug]-[date].md` (detailed, for next message) + entry in `docs/session-summary.md` (5-10 lines, for future sessions).

**Handoff sections:** current state, original task, confirmed decisions (each cited), work completed, work remaining, open questions, skills to load next, files to read first, do not.

**session-summary entry:** what changed (1-3 bullets), decisions made, pending (one line).

**Activate when:** session getting long, switching agents mid-task, ending with unfinished work.
# Handoff

When a session grows long, context degrades. Earlier decisions get diluted. A fresh agent starting mid-task without context makes wrong assumptions. The handoff document fixes this — it's a structured snapshot that lets any agent (or the same agent in a new session) pick up exactly where things left off.

This skill produces two outputs: a detailed handoff document (for the immediate next
message) and a short entry in `docs/session-summary.md` (for any future session).

## When to use

- Session is getting long and responses are slowing down
- Switching from one primary agent to another mid-task
- Ending a work session with unfinished work
- Before invoking `@gatekeeper` on a complex multi-PR task
- Developer asks to "save progress" or "wrap up"

## What to write

Save to a temp file path: use a name like `.handoff-[task-slug]-[date].md` in the project root.

```markdown
# Handoff — [task name]
Date: [date]
Session: [brief description of what this session was doing]

## Current state
[One paragraph: where things stand right now. What's done, what's in progress, what's blocked.]

## Original task
[The developer's original request, verbatim or closely paraphrased]

## Confirmed decisions
[Bullet list of every decision that was made and confirmed by the developer.
 Each decision cites where it was confirmed: "developer confirmed in step 3".]

## Work completed
[What was implemented, tested, or reviewed. File paths where relevant.]

## Work remaining
[What still needs to happen to finish the task. In order.]

## Open questions
[Anything unresolved that needs developer input before work can continue.]

## Skills to load in next session
[Which skills the next agent should load immediately.]

## Files to read first
[The 3-5 most important files for a fresh agent to read before doing anything.]

## Do not
[Any specific pitfalls, constraints, or things the next agent must not do,
 based on what was learned in this session.]
```

## Rules

**Do not duplicate** content already captured in other artefacts. Reference them instead:
- PRD → link to the GitHub issue or file path
- Plan → link to the plan file
- ADRs → link to `docs/adr/`
- Diffs → reference the branch name
- Test results → reference the test run output

**Be specific about file paths.** "The service layer" is not useful. `src/services/MissionService.java` is.

**Record what failed**, not just what succeeded. If an approach was tried and didn't work, say so — the next agent will waste time trying the same thing.

**Keep it short.** The handoff document should be readable in 2 minutes. If it's longer, you're duplicating instead of referencing.

## Also append to session-summary.md

In addition to the handoff document, append a dated entry to `docs/session-summary.md`
(create it if it doesn't exist). This is the durable cross-session record — the handoff
document is for the *next message*, this entry is for *future sessions* that may not
have access to the handoff file.

```markdown
## Session — [date]

### What changed
[1-3 bullets — files/areas touched this session]

### Decisions made
[Bullets, each citing where confirmed — same as "Confirmed decisions" above]

### Pending
[What's left to do, in one line]
```

Keep this entry short — 5-10 lines maximum. It is a pointer for future sessions to
orient quickly, not a duplicate of the handoff document. If `session-summary.md`
already has a "Pending" section from a previous session that this session resolved,
update that entry rather than leaving stale pending items.

## After writing

Tell the developer:
> "Handoff saved to `.handoff-[task-slug].md` and logged in `docs/session-summary.md`.
> Start a new session and say: 'Continue from handoff — read `.handoff-[task-slug].md` first.'"