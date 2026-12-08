---
name: executing-plans
description: Runs a written plan task by task, inline or with tiered executor subagents and checkpoint reviews. Loaded by the build phase at its execute step.
user-invocable: false
---

# Executing Plans

Execute a plan by dispatching a fresh executor per task at the tier the plan tags, with a checkpoint review every three to five tasks that runs a mutation for each "Reviewer looks at" item, then full suites, code review and survivability at plan end. A small plan runs inline under the same gates.

Cheap executors can transcribe a complete plan; a strong reviewer running real mutations shows whether the tests catch faults. The plan writer answers for completeness, the checkpoint reviewer for the tests, and the coordinator for both being done.

A request to execute a plan covers plan end, however it is worded ("just do it here", "with executor subagents"): after the last task, run plan end straight through, without stopping to ask whether to run it. `ship` asks how to integrate; a failing test, a plan hole or a High decision still stops you. Mutations already run, at a checkpoint, by a reviewer or by hand, don't stand in for plan end: code review reads the whole branch for bugs, which checkpoint reviewers don't look for, and survivability skips the mutations already killed (pass it their results) but always runs its chaos lane, at least one probe even for code with no external calls.

## Before you start

If the work has no triage record (the plan's **Risk** line, the spec header or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

Don't start implementation on main or master without the owner's consent.

## What the plan provides

This skill reads the plan format from `writing-plans`:

- **Tier** per task (`fast`, `standard` or `strong`), which picks the executor.
- **Callers that move with this task**, which the executor edits and tests in the same commit.
- **Reviewer looks at** items per task: a decision point, a mutation and the test that should kill it.
- **Checkpoints** table, which says when to run each checkpoint review and what it covers.
- **Trust boundary** line in the header, and the **Trust-boundary table** when it changed.
If any of these is missing, stop and send the plan back to `writing-plans`: tiers and checkpoints made up during execution were never reviewed with the plan.

Plans written with `writing-plans`' testing guide also give, per task, "no test" with its reason where there is no test, and the tests the task removes. Older plans may not; executors still refactor and remove tests that turn out redundant, as the implementer prompt says. That isn't a plan hole.

## Choose the path

Before the first task, say which path you are taking and why the plan qualifies (its task count and trust boundary), so the owner can object before work starts.

- **Inline:** a plan with **three tasks or fewer** (`inline_max_tasks` in `.claude/resistance-engine.json` changes the three) and **no trust-boundary change**, or a harness with no subagents. Load [references/inline.md](references/inline.md).
- **Subagents:** every other plan. Load [references/subagents.md](references/subagents.md): the process, tiered executors and checkpoint reviews. Dispatch each executor with [references/implementer-prompt.md](references/implementer-prompt.md) and each checkpoint reviewer with [references/checkpoint-reviewer-prompt.md](references/checkpoint-reviewer-prompt.md). The inline path uses both prompts too.

A plan that grows past that many tasks or touches a trust boundary during inline execution moves to the subagent path.

Track every task in the project's tracker (`issue_tracker` in `.claude/resistance-engine.json`, else the one the repo's instructions name: GitHub issues, beads, or another), not in a session-only to-do list. Record on the work item, per task: tier, attempts, escalations and tokens. `ship` turns these into the run record.

## Handling executor status

Executors report one of five statuses:

**DONE:** The task is committed with its tests and its callers' tests passing. Check the commit exists, then move on (or run the checkpoint if one is due).

**DONE_WITH_CONCERNS:** Read the concerns. Correctness or scope concerns go to the next checkpoint reviewer as an extra "looks at" item, or are resolved now if they block the next task. Observations are noted and carried on.

**NEEDS_CONTEXT:** Provide the missing context and resume the same executor.

**BLOCKED:** Assess the blocker:
1. A context problem: provide more context and resume the same executor.
2. Second failed attempt at the same step: escalate one tier.
3. The task breaks the per-task rule: send it back to the plan.

**PLAN_HOLE:** The plan contradicts itself, its tests, the spec or the code, or a decision is needed that the spec does not settle. Stop. A plan hole goes back to `writing-plans` (record it in the plan's change list). Classify a missing decision with `resistance-engine:assessing-risk`: a High one goes to the owner and back to the spec as an amendment (`specifying-work-items`, "Amending an approved spec"), and the tasks that depend on it resume after its sign-off; a Low or Medium one becomes a new row in the plan's `## Assumptions` and an entry in its change list. A must-not-change test that fails on today's code is a plan hole too: a High one, or any test of a security, privacy or data rule, goes to the owner and the spec; a Low or Medium one gets an `## Assumptions` row with the observed behaviour, and the plan, never the executor, rewrites the test to it. An executor that guesses writes a decision nobody made.

A retry at the same tier with nothing changed tends to fail the same way: change the context, the tier or the plan.

## Coordinator rules

- **Apply a small verified fix yourself.** When a reviewer hands you verified test code or a one-line fix, apply it, run the tests, and commit. Spawning a fix agent for a pre-verified change costs more than the change.
- **Resume, don't restart.** When an executor or reviewer stops (rate limit, timeout, a question), its work is saved: message the same agent to continue (in Claude Code, `SendMessage` to its id). Restart only when its context is the problem.
- **Give full text, not file paths.** Paste the task text, its callers and its "Reviewer looks at" items into the executor's prompt; never make it read the plan.
- **One executor at a time** in a shared checkout. Parallel executors conflict.
- **Check the commit.** After DONE, confirm the commit exists and its tests pass before dispatching the next task.
- **Carry deviations forward.** Every executor deviation from the plan goes to the next checkpoint reviewer to judge.
- **Reuse a check's scratch work; never ask a check to build.** Reviewers keep any scratch copy they build and report its path. When one holds applied plan work, start from it: the executor copies the task's tests in from the scratch copy, sees them fail, copies the task's code in from the scratch copy, sees them pass, and commits. When it holds a checkpoint's verified tests, copy them in, see them pass, and commit. Never brief a reviewer to delete its copy or to build the plan.

## Plan end

After the last task and its checkpoint:

1. Run the full suites — `test_command` in `.claude/resistance-engine.json` and every other test command the repository has, not only the plan's focused ones. Fix failures before review.
2. Load `resistance-engine:reviewing-code` for the whole branch diff. It sees across tasks, which checkpoint reviews don't, and finds real bugs on almost every plan.
3. Use resistance-engine:survivability, unless triage recorded the work as Low risk. Pass it every checkpoint report: it skips mutating decision points the checkpoints already killed, mutates the rest, and always runs its chaos lane.
4. Use resistance-engine:ship, which writes the run record and integrates the branch, even when the owner merges: keeping the branch or opening a PR are its options too.

Plan end is done when a code review covers the branch head (a `CODE_REVIEW` entry in `.review_log.jsonl` for this work item, or a review in this session after the last commit), a `SURVIVABILITY` entry covers the work unless it is Low, and `ship` has written the run record.
