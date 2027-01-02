---
name: build
description: Start here for a change to make, from a one-line fix to a planned work item. Triages it, then plans, tests and reviews it at the gates its risk calls for.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/phase-gate.py" *)
---

# Build

Make a change with as much process as its risk calls for: a one-line fix gets a test where one proves something, a review and a ship; a planned work item gets a plan, executors, checkpoints and survivability. Triage decides which.

Tell the owner the triage in one line and start. Don't ask whether to proceed unless the class is High; a bug fix on the High fix route goes ahead too, and stops before it merges.

Put the steps below in your task list before you start, and tick each one off. The steps most often skipped are loading triage, the refactor once the tests pass, and running review; triage and review have both caught changes that looked safe.

## Steps

1. **Triage.** If the work has no triage record (the spec header, the plan's **Risk** line, the work item or the PR description), load `resistance-engine:triaging-work`, even when the class looks obvious: it checks `RISK.md` and the High floors, which are easy to miss by eye, and writes the record later steps read. Then go where it says:
   - **Phase sessions first:** every phase runs in this session, unless the owner said yes to phase sessions for the item, which its spec header records. So for a Medium or High work item, read your own title (`get_session` with no `session_id`) before you take a route below. A session titled `<item> orchestrator` loads [references/phase-sessions.md](references/phase-sessions.md), which checks that yes and the gate before anything else: the title alone gives no permission. A phase session (titled `<item> phase: <phase>`) follows its handover. Any other session, or one that can't read its title, fetches and looks for the item's spec on the pushed branches (with no remote there is none), by the item's id in a branch or spec file name or by the branch the issue's note names. When that spec's header has a `**Phase sessions:**` line, the fetch fails, or you can't settle which spec is the item's, load [references/starting-phase-sessions.md](references/starting-phase-sessions.md) and go where it says; otherwise take the routes below. Low, Small and Trivial work take the routes below as before; so do a bug fix on the High fix route and a held flaw; a phase session stops where its handover says.
   - **Epic or unclear:** load `resistance-engine:explore`, and stop here.
   - **Feature**, or a **work item** that is Medium or High: load `resistance-engine:design`, and stop here. Come back with the approved spec.
   - **High at any size**, a one-line change included: load `resistance-engine:design`. High needs a spec and the owner's answer before anything irreversible. The exception, whatever its size, is a bug fix that triage put on the **High fix route** (`resistance-engine:triaging-work`): a Trivial one goes to step 4, any other to step 2, and the owner approves the finished fix instead.
   - **A bug whose cause isn't known yet:** load `resistance-engine:debugging` first.
   - **Small**, a **Low work item**, or an approved spec from `design`: go to step 2.
   - **Trivial** and not High: go to step 4. So does a Trivial fix on the High fix route.

2. **Plan.** Load `resistance-engine:writing-plans`, Small changes included: a Small plan is short, and it is where the callers and the tests are decided. Its script checks run for every plan; its risk assessor and one self-review pass run for Medium and High.

3. **Execute.** Load `resistance-engine:executing-plans`. Its plan end runs the full suites, code review (`reviewing-code`), survivability unless the class is Low, and `ship`. Steps 4 to 7 below are for a change with no plan.

4. **Make the change (Trivial).**
   - Write a test only where it proves behaviour someone relies on. Docs, comments, config, and a rename the existing tests cover get none: run an exact check instead (the file renders, the config loads, the old name is gone).
   - Where there is a test, write it first and see it fail for the reason you expect, then make it pass.
   - **Refactor once it passes,** before review: passing tests are what make it safe. Read the code the change touched for duplication, a name or a branch the change introduced or made worse; fix that and run the tests again. Where nothing needs changing, note what you looked at and why. Name older problems beside it (duplication the change didn't add) in the hand-off rather than fix them here. Remove any test the change made redundant, but never one that guards a security, privacy or data rule; that needs the owner.

5. **Verify.** Run the repository's test command (`test_command` in `.claude/resistance-engine.json`, else the one `AGENTS.md` or `CLAUDE.md` names), and the check from step 4, after the last edit, and read the output. Say the change works only with that output in hand.

6. **Review.** Load `resistance-engine:reviewing-code`. No class skips it, Low and Trivial included: it is the one gate every change gets, and where a change triaged too low is caught. It dispatches the code-reviewer with the triage record, logs the review, and sends the change back if the diff is riskier than it was triaged.

7. **Ship.** Load `resistance-engine:ship`. Put the triage line in its hand-off: the PR description, or your final message when there is no PR.

## Before your final message

Check: `triaging-work` was loaded or a triage record already existed; the code review ran and is logged (a `CODE_REVIEW` entry for this change); the triage line is in the hand-off; for a change with no plan that changed code, the hand-off says what the refactor looked at and what it changed, or why nothing; the run record is written (by `ship`, or under *Throughout* when the run stopped before it), unless *Throughout* says this session writes none. If one is missing, do that step now.

## Throughout

- **When the run stops in this phase** (it waits for the owner's approval or answer, or is abandoned), load `resistance-engine:recording-runs` and write the run record before your final message. A hand-off to another phase in the same session writes none: the skill that ends the run writes it, which is `ship` when the run gets there. A phase session writes its own when it finishes its phase, before its hand-over message (`recording-runs`). A session that step 1 stopped, because another session has the item or it can't settle which session does, writes none while it is stopped, and neither does one that has created the item's orchestrator, except with an amendment or a withdrawal: the item's phase sessions are writing that branch, and a second writer loses work.
- **When the owner asks for phase sessions** for a Medium or High work item, load `resistance-engine:design` if its planning hasn't started: that skill records the request. A bug fix on the High fix route has no spec to record it in, so say that it can't have them. Once planning has started, say that it is too late, because this session already holds the plan's context, and go on here unless another session has the item.
- **Before a command that writes outside the working tree** (a database, cloud resources, git history, a deploy, a message), load `resistance-engine:assessing-risk` and apply its agent-actions lens.
- **Re-triage when a step finds the class is higher** (a plan touches a `RISK.md` path, the reviewer escalates, the `RISK.md` hook flags an edit): update the record and follow step 1 again from the new class. A bug fix that rises to High is checked for the High fix route then.
- **After compaction,** load this skill again. The triage record says which gates apply; the state of the branch says which step you're at (a plan exists, tasks are committed, a review is logged). Check your own title with `get_session` first: a phase session stops where its handover says, and an orchestrator (titled `<item> orchestrator`) loads [references/phase-sessions.md](references/phase-sessions.md) again and checks the gate before it creates anything. Any other session on a Medium or High work item reads the `**Phase sessions:**` line on the pushed branch again, as step 1 says, before it changes anything: the owner's answer is there, and may be missing from what you remember.
