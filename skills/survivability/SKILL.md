---
name: survivability
description: Proves the tests resist realistic faults (mutation and chaos lanes) before a branch ships. Loaded at plan end for Medium and High.
user-invocable: false
---

# Survivability

**Before you start:** if the work has no triage record (the spec or epic header, the plan's **Risk** line, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

Survivability proves two things before a branch ships: the tests catch faults in the changed logic, and the system degrades safely under realistic disruption. Run the sections below in order. The gate passes only when no surviving mutant is a High or Medium weak test (see the triage in the mutation lane) and every chaos probe degrades safely and restores; otherwise the work goes back to implementation, and `ship` waits.

## When it runs

- After implementation, before `ship`. At plan end it follows code review; when `ship` loads it because no `SURVIVABILITY` entry covers the item, run it then, without going back for a review first.
- When the change touched executable logic. A change with no executable logic has nothing to mutate.
- Not when triage recorded the work as Low risk (`resistance-engine:triaging-work`): a Low change is code only, covered by its tests and undone by a revert, so code review is its last gate. Run it if the class was raised later.

## Steady-State Preflight

Before any experiment:

1. name one explicit steady-state verification command
2. name the expected healthy signal for that command
3. name one focused test command for the changed logic

If any item is missing, stop. No experiment runs without a measurable baseline.

## Lane Selection

The chaos lane always runs. The mutation lane runs only where no earlier mutation has already proved the tests.

Checkpoint reviews in `executing-plans` mutate each "Reviewer looks at" item on a scratch copy and log it as `CHECKPOINT_REVIEW`. Mutating the same decision points again is redundant; skipping the lane where no checkpoint mutated is where survivors were missed. So:

1. List every changed decision point in the branch diff (see the definition in the mutation lane below).
2. Map each one to a checkpoint mutation that covered it, from the checkpoint reports and their `CHECKPOINT_REVIEW` entries. A decision point counts as covered only if that mutation was killed, and the code has not changed since. Any decision point changed after the last checkpoint (for example a code-review fix) is uncovered.
3. Choose the lane:
   - **`skipped`**: checkpoints mutated every changed decision point. Name the checkpoints that covered them in `--reason`.
   - **`uncovered-only`**: some were covered. Run the mutation slate on the uncovered decision points only, with the same bounds.
   - **`full`**: run the full slate on the inline fast path, under `executing-plans`' inline path without checkpoints, on any plan with no checkpoints, and whenever the checkpoint reports are missing or don't show killed/survived per item.

Skip the lane only on those reports, not on a statement that checkpoints ran: a checkpoint that didn't report per item may not have mutated the decision point at all.

## Mutation Probe Lane

Mutation testing measures test effectiveness, not line coverage.

For a small change, run 3 representative probes:

1. boundary/condition mutation
2. failure-path removal or happy-path bias mutation
3. returned-value or state mutation

For broader changes, add 1 probe per additional meaningful decision point, capped at 5 total.

Treat a meaningful decision point as a modified branch condition, guard clause, or early-return path that can independently change control flow.

Loop for each probe:

1. apply one reversible mutation
2. rerun the same focused test command
3. classify the result as killed or survived
4. restore the original state before the next probe

Triage each surviving mutant before logging round 1:

- **`equivalent`:** no test could tell the mutant from the original, because the observable behaviour is the same (`i >= 1` against `i > 0` on integers). Say why no input distinguishes them.
- **`weak-test`:** a real gap, rated by the behaviour the mutant changed:
  - **High:** the decision point is named by a `RISK.md` area, a Medium or High row of the plan's `## Risk register` or trust-boundary table, or the spec's `## Risk`.
  - **Low:** only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on, such as log or message wording, or a debug-only path. A decision point that matches a High source is never Low.
  - **Medium:** every other behavioural change, and any case where Low isn't clear.

If any survivor is a High or Medium weak test, fail the gate and route the work back to implementation hardening: add behavioural assertions tied to the rule the code implements, not an assertion whose only job is to kill one mutant. `equivalent` and Low survivors don't fail the gate; they are recorded in `--reason` (Review Log Submission).

## Chaos Probe Lane

For local-only changes, run 1 chaos probe minimum.

For dependency-touching changes, run 2 chaos probes minimum, capped at 3 total.

Treat a dependency-touching change as any change that adds, removes, or modifies a call boundary to a network service, subprocess, filesystem path outside the working tree, or other external dependency surface.

Use realistic faults such as:

- 500ms latency
- timeout
- null response
- dependency unavailable

Give each chaos probe the fault, the expected safe degradation behaviour, explicit abort/restore steps, and a rerun of the steady-state command.

If a chaos probe causes unsafe degradation or restore cannot complete, fail the gate and route the work back to implementation hardening before finish.

## Review Log Submission

Append a bounded experiment summary to `.review_log.jsonl` with the append CLI described in the `resistance-engine:recording-runs` skill, using `--skill survivability --phase SURVIVABILITY`. Keep full stdout/stderr, full diffs and secret-bearing output out of the log: it is committed with the work.

Every entry records the lane and the **first slate**: the first mutation run, before any test was hardened, counted as below.

- `--mutation-lane full|uncovered-only|skipped`
- `--first-slate <K>/<N>` (omit only when the lane was skipped): K is the mutants killed, and N is K plus the High and Medium weak-test survivors. `equivalent` and Low survivors are in neither. When no mutant was killed and none fails the gate (every mutant survived as `equivalent` or Low, or nothing changed is mutable), the slate is `0/0`, and a `PASS` needs `empty_slate=<why>` in `--reason`.
- the survivability score in `--reason`: `mutation_killed=<killed>/<total> chaos_passed=<passed>/<total> excluded=<n> low_risk=<n>`. `mutation_killed` counts every mutant, `excluded` the `equivalent` survivors and `low_risk` the Low ones. Round 1 needs all three mutation fields, at 0 when there are none, and they must add up: killed is K, and total is N plus `excluded` plus `low_risk`. After the counts, add one `<class> <location>: <why>` item per `equivalent` or Low survivor, and write no `mutation_killed=`, `excluded=` or `low_risk=` in the items: the CLI counts each field once. Keep `--reason` within 2,000 characters by cutting items, never the counts.

**Failing survivors mean FAIL, then hardened.** If any survivor is a High or Medium weak test, log round 1 with `--verdict FAIL` and one `critical:weak-test:<mutant and location>` finding per failing survivor, so the retrospective counts each weak test that failed the gate. `equivalent` and Low survivors are never findings. Harden the tests, rerun the slate and the chaos lane, then log round 2 in a command of its own, after round 1 is accepted (the CLI refuses round 2 until round 1 is in the log), with the same `--first-slate`, the new score, `--verdict PASS` and `--reason` starting `FAIL -> hardened`. The CLI rejects a round 1 whose slate, findings, verdict and counts disagree. It can't tell a hardened rerun from a first slate, so never log the hardened rerun as round 1: the first slate is the measure of how good the tests were before survivability ran.

A chaos probe that degrades unsafely is logged the same way: round 1 `FAIL` with a `real-bug` finding, then the rerun after the fix.
