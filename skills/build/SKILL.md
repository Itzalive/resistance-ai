---
name: build
description: Start here for a change to make, from a one-line fix to a planned work item. Triages it, then plans, tests, reviews and ships it at the gates its risk calls for.
---

# Build

Make a change with as much process as its risk calls for: a one-line fix gets a test where one proves something, a review and a ship; a planned work item gets a plan, executors, checkpoints and survivability. Triage decides which.

Tell the owner the triage in one line and start. Don't ask whether to proceed unless the class is High.

## Steps

1. **Triage.** If the work has no triage record (the spec header, the plan's **Risk** line, the work item or the PR description), load `resistance-engine:triaging-work`. Then go where it says:
   - **Epic or unclear:** load `resistance-engine:explore`, and stop here.
   - **Feature**, or a **work item** that is Medium or High: load `resistance-engine:design`, and stop here. Come back with the approved spec.
   - **High at any size**, a one-line change included: load `resistance-engine:design`. High needs a spec and the owner's answer before anything irreversible.
   - **A bug whose cause isn't known yet:** load `resistance-engine:debugging` first.
   - **Small**, a **Low work item**, or an approved spec from `design`: go to step 2.
   - **Trivial** and not High: go to step 4.

2. **Plan.** Load `resistance-engine:writing-plans`. Its self-review runs for every plan; its risk assessor and alignment check run for Medium and High.

3. **Execute.** Load `resistance-engine:executing-plans`. Its plan end runs the full suites, code review (`reviewing-code`), survivability unless the class is Low, and `ship`. Steps 4 to 7 below are for a change with no plan.

4. **Make the change (Trivial).**
   - Write a test only where it proves behaviour someone relies on. Docs, comments, config, and a rename the existing tests cover get none: run an exact check instead (the file renders, the config loads, the old name is gone).
   - Where there is a test, write it first and see it fail for the reason you expect, then make it pass.
   - Refactor once it passes, and remove any test the change made redundant. Never remove a test that guards a security, privacy or data rule; that needs the owner.

5. **Verify.** Run the repository's test command, and the check from step 4, after the last edit, and read the output. Say the change works only with that output in hand.

6. **Review.** Load `resistance-engine:reviewing-code`, whatever the class. It dispatches the code-reviewer with the triage record, logs the review, and sends the change back if the diff is riskier than it was triaged.

7. **Ship.** Load `resistance-engine:ship`. Put the triage line in its hand-off: the PR description, or your final message when there is no PR.

## Throughout

- **Before a command that writes outside the working tree** (a database, cloud resources, git history, a deploy, a message), load `resistance-engine:assessing-risk` and apply its agent-actions lens.
- **Re-triage when a step finds the class is higher** (a plan touches a `RISK.md` path, the reviewer escalates, the `RISK.md` hook flags an edit): update the record and follow step 1 again from the new class.
- **After compaction,** load this skill again. The triage record says which gates apply; the state of the branch says which step you're at (a plan exists, tasks are committed, a review is logged).
