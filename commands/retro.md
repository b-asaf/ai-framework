---
description: Look back on a session and propose fixes to the agent's environment; records your answer to each review finding.
agent: build
---

Run a retrospective on this session, or on the one the developer names. Propose only: apart from
the feedback log below, change nothing until the developer picks a proposal.

## 1. Review feedback

For each review finding in the session (F-001, ...), ask the developer in one message which it was:
`fixed`, `wrong`, `intentional` or `not-worth-it`. Never guess an answer. Ask too whether the review
missed a bug. Append one line per answer to `review-feedback.md` in the project's folder for
generated files (`.ai-framework/`, or `generatedDir` in `.ai-framework.json`; see AGENTS.md Check 1):

`<date> | <finding id or "missed"> | <answer> | <category> | <one-line reason>`

No findings and no missed bug: write nothing.

## 2. Proposals

Ask what went wrong, then read the session for struggles: long searches, repeated failures,
corrections by the developer, denied or expensive commands. Each proposal cites the moment it
comes from; drop any that cannot. Use the first fix type that works:

1. An automated check (test, lint rule, hook, permission rule in `opencode.json`). Look for an existing
   one that is not connected first. A written rule that was skipped needs a check, not stronger wording.
2. A reviewer rule, only for a judgement call that no check can make.
3. A pointer to the right file, from a file the agent already reads.
4. Deleting an instruction that changed nothing.

`AGENTS.md` is the last place for a new rule. List at most five proposals, most severe first, each
marked `project` or `framework`. None is a valid result.

## 3. After the developer picks

A `project` proposal goes through the normal task flow. A `framework` proposal is a short note printed
in your reply, for the developer to take to the framework repository. Create no file, branch, commit or
pull request for it, and never work in the framework's own folder: your tools run from it. That
repository is public: the note holds no project, company or person names, no paths, no code from the
project and no secrets.
