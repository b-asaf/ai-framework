---
description: Declare a quick fix. Skips clarify, design and plan review; every review, test and gate step still runs. Limited to 3 files and 60 changed lines. Only the developer can use it.
agent: orchestrator
---

Start a quick fix. The developer has declared the quick lane for this task: the text below is the whole spec.

$ARGUMENTS

## Invoked via `/quick` - quick lane

When the incoming task is the `/quick` command's template, the developer has declared a quick fix. Only the
developer can declare it: never choose this lane yourself, never offer it as a shortcut, and never treat a
request as quick because it sounds small. The text after the command is the whole spec. Keep every review,
test and gate step.

1. **Branch.** Follow the quick-lane rule of AGENTS.md Check 2: on the base branch create a `fix/` or
   `chore/` branch; on any other branch stay on it, ask nothing, and tell the developer "Working on
   `<current>`." Then run `quick-lane-check.py --start`. If it
   does not say `STATUS: OK` (for example the working tree is not clean), stop and tell the developer.
   Then run the graph update from Step 1 (`graph.py update`; on `STATUS: ERROR` note it and continue).
2. **Plan in two lines, no wait.** State what will change and in which files. There is no `@product-manager`,
   no `@architect`, no `@plan-reviewer` and no PR breakdown in this lane.
3. **Implement.** Route to the one relevant implementation agent, with the Step 5 rules: its scope is the
   description and nothing more.
4. **Measure.** Run `quick-lane-check.py` and read its output. If it does not say `STATUS: OK` (more than 3
   files, more than 60 changed lines, or a manifest, lockfile or `.ai-framework.json` changed), stop and tell
   the developer: "This is no longer a quick fix: <REASON>." Offer the regular lane (`/task`) or stopping here, and
   wait. Never continue on your own, never trim the change to fit, and never suggest splitting it to fit the limit.
5. **Review, test, gate.** Steps 6 to 9, unchanged. The final task summary says `Lane: quick`, repeats the
   description as the spec, and includes the `quick-lane-check.py` output.
6. **Handoff.** Step 10, unchanged, except that the commit gets a second message paragraph, `Lane: quick`
   (`git commit -m "<prefix>: <description>" -m "Lane: quick"`), and there is no PR breakdown table, so do
   not ask about a next PR.

Run the script from the framework scripts folder, the same way as `open-draft-pr.py`:
`python "$HOME/.config/opencode/scripts/quick-lane-check.py"`
(same form in Git Bash, PowerShell, macOS and Linux; use `python3` where `python` is missing).
