# Closed risks: existing controls and keeping them closed

Load this before you count a risk Closed by a control already in the code, offer a preparatory test, or carry a Closed risk into a plan or a code review. The proof is always a control in the code and a test that fails without it. What changes by stage is who shows that the test bites.

## The proof at each stage

- **Spec.** Only a control already in the code can close a risk: cite its file and lines, and the existing test. The spec writer shows the test bites with one mutant: remove the control in a scratch worktree (`git worktree add "$(mktemp -d)/mutant" <commit>`), run the test, see it fail, then remove the worktree (`git worktree remove --force <path>`). The command and the failing output go in the spec's `## Closed risks`. A control the spec plans to add stays open.
- **Plan.** A risk the spec closed with that evidence is carried by reference: the spec's `## Closed risks` row is the evidence. The plan's must-not-change tests run first on the code as it is then, which re-checks the test. A risk the plan newly closes by an existing control needs the same mutant from the session writing the plan, with the output in the plan and a must-not-change row in the plan.
- **Code review.** A carried closure stays Closed while the reopen check below passes. The reviewer compares the rows with the spec and plan at their first approval, and any row added or changed since goes to the owner (`resistance-engine:reviewing-code`). No new closure by an existing control: a read-only reviewer can't make a mutant.

With no mutant, or a mutant the test survives, the risk stays open.

## Recording it

- A row in the spec's `## Closed risks` (the plan's `## Must not change` for a risk the plan closes): the behaviour the control gives, in Given/When/Then form with concrete values (a spec's row cites its `MNC<n>` without restating it), the test file, the entry point (the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's file and lines. A row with no entry point leaves its risk open.
- The class reads `Closed: MNC<n> @ <commit>`, on a spec's `## Closed risks` row and a plan's register row. `MNC<n>` is the `## Must not change` row for the behaviour the control gives. `<commit>` is the commit the evidence was taken against, and one a rebase won't remove: for a control and test already on the default branch, the branch's base commit on it (`git merge-base HEAD <default branch>`); for a preparatory test, its own commit. That test's branch isn't rebased after it; after a rebase, re-record the row with the new commit.
- A spec that closes a risk by existing code has `## Closed risks`, whatever its class; it is the only register a spec keeps (#162).

## The reopen check

A Closed risk reopens when a change touches any of:
- the test's body or its fixtures;
- the control's cited lines;
- the call path from the entry point to the control, so the control may no longer stand between them (for example, new code that reaches the data another way).

This is a judgment, not a fixed set of files or lines. Start from `git diff <commit> HEAD -- <test file> <control file>`: its old side is numbered as at `<commit>`, as the lines are cited. Then read the change's edits on the path from the entry point. A touch you can't rule out, or an unreachable `<commit>`, reopens the risk. The diff also shows default-branch changes merged in since `<commit>`, so someone else's edit can reopen a risk; that is by design, not a fault of the work. A reopened risk is scored again and the work re-triages; at code review that is a risk escalation.

## A preparatory test

When a spec's only open High risks are each answered by a control already in the code that has no test, and a test through the entry point could pin it, offer the owner a preparatory change: one test per control, adding no behaviour.
- The entry point is named in the offer and then in the `## Closed risks` row: the outermost function, command or endpoint that callers outside the change reach, from which the code the work will change is reached through calls. With several, one test per entry point.
- A risk in a path the work adds doesn't qualify: a test of today's code can't fail when the new path breaks the control.
- It never lowers a class set by a floor or a `RISK.md` path.
- Offer it with the High questions at the first gate, or, for a High risk the spec's `risk-assessor` raises later, with the `[SPEC-APPROVED]` request. Commit it only after the owner accepts: it is the one exception to "No implementation before the gate" (`specifying-work-items`).
- Commit it on the work item's branch; it need not be the branch's first commit. It goes through `resistance-engine:build` as Low, unless a floor or `RISK.md` path sets it higher. Each test is shown by one mutant to fail without its control, recorded in its code review, which passes before the spec's class is settled.
- The commit that records the spec's `[SPEC-APPROVED]` status line comes only after the test's commit and its passed code review, with the mutant recorded, even when the owner approves in the same reply, and the spec's `Closed: MNC<n> @ <commit>` row is in that commit, so the spec's baseline holds it. If the review fails or the mutant survives, the risk stays open, the spec stays High, and the owner is asked for approval again.
- The risk is then Closed, recorded as above. The owner may agree to move the spec to Medium: moving a class down needs the owner (`resistance-engine:triaging-work`, "Re-triage"). A spec that was ever High (a committed triage line reads `Risk: High`) and is moved down still ends with the owner's `[SPEC-APPROVED]` after its audit, which code review takes as its baseline. A spec moved down before its file is first committed has its High triage line committed before the downgrade.
