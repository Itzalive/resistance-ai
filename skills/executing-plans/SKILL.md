---
name: executing-plans
description: Carries out a design document group by group, inline or with an executor and a checkpoint per group. Loaded by the build phase at its execute step.
user-invocable: false
---

# Executing Plans

Carry out a design document one checkpoint group at a time: an executor writes each group's code and tests and commits as it goes, then a checkpoint breaks the changed code on purpose to find weak tests. Then plan end: full suites, code review, survivability and `ship`. A plan that is a single group, with no trust-boundary change, runs inline under the same gates.

The design says what to build and why; the executor decides how, on the branch, where the code runs. The checkpoint answers for the tests, code review for the bugs, and the coordinator (you) for both being done.

A request to execute a plan covers plan end, however it is worded ("just do it here", "with executor subagents"): after the last group, run plan end straight through, without stopping to ask whether to run it. `ship` asks how to integrate; a failing test, a plan hole or a High decision still stops you. A phase session (its title `<item> phase: <phase>`) starts and stops where its handover says instead: an execution session stops after the last group's checkpoint, before plan end, and a review-and-ship session starts at plan end. Faults already put in, at a checkpoint, by a reviewer or by hand, don't stand in for plan end: code review reads the whole branch for bugs, which checkpoints don't look for, and survivability skips the decision points the checkpoints covered (it reads their records) but always runs its chaos lane, at least one probe even for code with no external calls.

## Before you start

If the work has no triage record (the plan's **Risk** line, the spec header or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

Don't start implementation on main or master without the owner's consent.

## What the design provides

This skill reads the format `writing-plans` writes: the **Checkpoints** table of groups, and per task the outcome, the acceptance criteria it **Covers**, its **Callers**, the **Tests** it needs and any **After** order; the **Trust boundary** line, and the table when it changed. If there are no groups, or a task is in none, send the plan back to `writing-plans`: groups made up during execution were never checked with the design. A plan in the older format, with code and tiers, still runs: treat its code as a draft, its "Reviewer looks at" items as faults to try, and its tiers as nothing.

## Choose the path

Before the first group, say which path you are taking and why the plan qualifies (its group count and trust boundary), so the owner can object before work starts.

- **Inline:** a plan that is **one group** with **no trust-boundary change**, or a harness with no subagents. Load [references/inline.md](references/inline.md). The old task-count cut-off, `inline_max_tasks`, is gone (#144, #170).
- **Subagents:** every other plan: one executor subagent per group, dispatched with [references/implementer-prompt.md](references/implementer-prompt.md), then a checkpoint reviewer with [references/checkpoint-reviewer-prompt.md](references/checkpoint-reviewer-prompt.md). Load [references/subagents.md](references/subagents.md) for the loop and the checkpoint. The inline path uses the checkpoint prompt too.

The main session dispatches every executor and reviewer, since a subagent can't start one. One executor at a time in a shared checkout.

Track every group in the project's tracker (`issue_tracker` in `.claude/resistance-engine.json`, else the one the repo's instructions name), not a session-only to-do list; a held flaw is the exception, and stays in the session (`resistance-engine:assessing-risk`, `held-flaws.md`). Record per group: the executor's model, attempts and tokens. `ship` turns these into the run record; in an execution phase session, they go into that session's own record, with its plan changes and slips, before it hands over (`recording-runs`).

## Forward only

Code and tests are written in whatever order suits the work and committed task by task, with the task's tests and its callers' tests passing. A later fix is the next commit: no rebase, no amend, no replay. Later tasks never depended on an earlier task's text, so nothing needs adapting. The exception is must-not-change tests: they come first and pass on today's code, before any production change, because they record what the change must keep.

## Finding weak tests

**The goal.** A weak test would pass even if the behaviour it is there for broke; a behaviour with no test counts too. Each checkpoint finds both in the group's changed code, and leaves a record the code reviewer and survivability read.

**Expected at each checkpoint:**
- **Break the changed code on purpose,** with a mutation tool where the language has one. Count a fault as caught only when a test fails on an assertion: a test that fails because the code raised an error, or returned nothing, has shown nothing.
- **Where the tool's faults don't reach a changed behaviour, or are caught only by tests that check something else, write a few faults aimed at that behaviour,** from the code's contract, not from the test, and record each with the assertion it broke.
- **A fault in changed code that no test catches** gets a test, or a recorded reason it doesn't matter.
- **A fresh-context reviewer reads the tests against the acceptance criteria,** and judges whether the recorded faults are realistic and the reasons sound.

**Left to judgement:** which tool and operators, how many targeted faults a behaviour needs, and when a surviving fault is acceptable. Write the reason down.

**Why** (#144's downstream baseline): almost all real weak-test findings were untested behaviour or faults no test caught, not tests that couldn't fail, so a surviving fault gets the firmest rule. Counting any failure as a catch credited 4 of 5 deliberately weak tests, and counting only assertion failures still credited one that checked only the return type. Faults aimed at the claimed behaviour told weak from good in every case tried. No fault finds a test that faithfully checks the wrong behaviour; only reading the tests against the criteria does.

## Handling executor status

Executors report one of five statuses:

**DONE:** The group's tasks are committed with their tests and their callers' tests passing, and the fault record is in the report. Check the commits exist and the tests pass, then run the checkpoint.

**DONE_WITH_CONCERNS:** Read the concerns. Correctness or scope concerns go to the checkpoint reviewer, or are resolved now if they block the next group. Observations are noted and carried on.

**NEEDS_CONTEXT:** Provide the missing context and resume the same executor.

**BLOCKED:** The executor stopped on a failure it couldn't fix rather than building on it. Assess it: a context problem gets more context and the same executor; a second failed attempt at the same task gets a stronger model; a group too big to hold goes back to the plan to be split. A retry with nothing changed tends to fail the same way.

**PLAN_HOLE:** The design contradicts itself, the spec or the code, or a decision is needed that the spec does not settle. Stop. A plan hole goes back to `writing-plans` (record it in the plan's change list). Classify a missing decision with `resistance-engine:assessing-risk`: a High one that changes behaviour goes to the owner and back to the spec as an amendment (`specifying-work-items`, "Amending an approved spec"), and the tasks that depend on it resume after its sign-off (a phase session, titled `<item> phase: <phase>`, doesn't amend the spec but hands the gap back to the spec session, as that section says, and the owner answers there); a High decision of the other three kinds, on work with a spec, goes to the owner, is recorded in the design and raises the plan's **Risk** line to High (`writing-plans`, "Open decisions and assumptions"); with no spec, on the High fix route included, a High decision sends the work to `design`; a Low or Medium one becomes a new row in the plan's `## Assumptions` and an entry in its change list. A must-not-change test that fails on today's code is a plan hole too: a High one, or any test of a security, privacy or data rule, goes to the owner and the spec; a Low or Medium one gets an `## Assumptions` row with the observed behaviour, and the plan, never the executor, rewrites the test to it. An executor that guesses writes a decision nobody made.

## Coordinator rules

- **Apply a small verified fix yourself.** When a reviewer hands you verified test code or a one-line fix, apply it, run the tests, and commit. Spawning a fix agent for a pre-verified change costs more than the change.
- **Resume, don't restart.** When an executor or reviewer stops (rate limit, timeout, a question), its work is saved: message the same agent to continue (in Claude Code, `SendMessage` to its id). Restart only when its context is the problem.
- **Give full text, not file paths.** Paste the group's tasks, their callers, the design decisions they apply and the spec's criteria into the executor's prompt; never make it read the plan.
- **Check the commits.** After DONE, confirm the commits exist and the tests pass before the checkpoint.
- **Carry deviations forward.** Every deviation from the design goes to the checkpoint reviewer to judge.
- **Reuse scratch work.** Reviewers keep any scratch copy they build and report its path; copy verified tests in from it rather than retyping them.

## Plan end

After the last group and its checkpoint:

1. Run the full suites: `test_command` in `.claude/resistance-engine.json` and every other test command the repository has, not only the focused ones. Fix failures before review.
2. Load `resistance-engine:reviewing-code` for the whole branch diff. It sees across groups, which checkpoints don't, and finds real bugs on almost every plan. Give it every `accepted` fault and every must-not-change reason the checkpoints logged: it judges each one.
3. Use resistance-engine:survivability, unless triage recorded the work as Low risk. It reads the checkpoints' fault records, breaks only the decision points they didn't cover, and always runs its chaos lane.
4. Use resistance-engine:ship, which writes the run record and integrates the branch, even when the owner merges: keeping the branch or opening a PR are its options too.

Plan end is done when a code review covers the branch head (a `CODE_REVIEW` entry in `.review_log.jsonl` for this work item, or a review in this session after the last commit), a `SURVIVABILITY` entry covers the work unless it is Low, and `ship` has written the run record.
