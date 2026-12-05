---
name: build
description: Build phase. Use for a change ready to make, from a one-line fix to a planned work item, or when unsure which phase fits: it triages first and sends unready work on.
---

# Build

Turns a triaged change into a reviewed branch: plan where one is needed, tests first where code changes, verification, code review, then `ship`. It is also the default entry point: step 1 triages, and work that isn't ready to build moves to the phase that fits it.

## Steps

1. **Triage.** If the work has no triage record (the issue, the spec header, the plan's **Risk** line or the PR description), load `resistance-engine:triaging-work`. Then go where the record says the work starts:
   - "Epic or unclear": load `resistance-engine:explore` and write no code.
   - Feature, or a work item that is Medium or High: load `resistance-engine:design`. Come back here when its spec is approved.
   - A bug whose cause isn't known: load `resistance-engine:debugging` first; come back with the cause.
   - Small, Trivial, or a Low work item: continue here.

   A High class always goes to `design` first, whatever the size: it needs a spec and the owner's answers before anything irreversible.
2. **Plan.** Unless the record says Trivial, load `resistance-engine:writing-plans`. Its gates follow the recorded class: self-review on every plan, plus the alignment check and the fresh risk register at Medium and High. If the plan touches a path that makes the class higher (a `RISK.md` area, or the `RISK.md` hook flags an edit), re-triage and follow step 1 again.
3. **Make the change.**
   - **With a plan:** load `resistance-engine:executing-plans`. It runs the tasks, the checkpoint reviews and plan end (full suites, `reviewing-code`, and `survivability` unless the class is Low). Then go to step 6.
   - **Trivial, no plan:** make the change in place, with these rules:
     - write a test only where it proves behaviour, and see it fail first; docs, comments, config and a rename the existing tests cover need none;
     - refactor once it passes;
     - remove any test the change makes redundant, except one guarding a security, privacy or data rule.
4. **Verify.** Run the commands that prove the change (the tests it touches, the full suite where the repo has one, the linter or build it would break) and read their output before saying it works. A claim of done cites the command and its result.
5. **Code review.** Load `resistance-engine:reviewing-code` for the branch diff. It runs on every change, whatever the class: the reviewer reclassifies from the diff, which is where a change triaged too low is caught. A diff above its triaged class goes back to step 1 at the higher class.
6. **Ship.** Load `resistance-engine:ship`.

## Gates by class

The record's class sets the gates; size only sets the entry point. `triaging-work` holds the full table.

| Step | Low | Medium | High |
|---|---|---|---|
| Spec | none (`design` only if there are behaviour decisions) | `design`, written in one pass with defaults applied | `design`, with the owner's answers and approval first |
| Plan | `writing-plans` unless Trivial | `writing-plans` | `writing-plans` |
| Code review | every change | every change | every change, plus `security-review` where the security lens is loaded |
| Survivability | skipped | `survivability` | `survivability`, both lanes in full |

## After compaction

Load this skill again and read the triage record and the plan's task list. Resume at the first step whose output is missing: no plan file means step 2, unfinished plan tasks mean step 3, no code-review entry for the branch head means step 5.
