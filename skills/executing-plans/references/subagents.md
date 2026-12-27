# Subagent path

Loaded by `executing-plans` for a plan of more than one group, or one with a trust-boundary change. Statuses, coordinator rules and plan end are in SKILL.md.

## The loop

For each row of the plan's **Checkpoints** table, in order:

1. **Dispatch one executor for the group** with `references/implementer-prompt.md`, on the session's model unless the group's work calls for a stronger one (a trust boundary, a conditional write, concurrency, a migration). It carries out every task in the group, runs the tests after each, commits each, and stops on a failure it can't fix. Then it breaks the group's changed code and reports the fault record.
2. **Handle its status** (SKILL.md). On DONE, check the commits and the tests.
3. **Run the checkpoint:** dispatch a fresh-context reviewer with `references/checkpoint-reviewer-prompt.md`, on Opus or the strongest model the harness offers: the checkpoint is where test strength is judged. Give it the executor's report, fault record included.
4. **Handle its findings,** then log the checkpoint and go to the next group.

## Handling findings

- Weak tests and slips: apply the reviewer's verified test or fix as a commit on top (the coordinator rules in SKILL.md), then send the fix commit to the same reviewer to confirm. A fault the fix now catches is logged as `added`.
- Plan holes: go back to the plan and record the change. High spec holes: go back to the spec as an amendment, and the tasks that depend on it wait for its sign-off; other High decisions on work with a spec go to the owner and are recorded in the plan, which raises its **Risk** line to High (with no spec, the work goes back to `design`), the High fix route included; Low and Medium ones become rows in the plan's `## Assumptions`.
- Real bugs: fix them, with a test that fails on the bug, as the next commit; the same reviewer re-checks.

**Use the same reviewer for later rounds** of a checkpoint: it verifies its own findings at a fraction of a fresh reviewer's cost. Start a new reviewer only for the next group.

## Logging

Log every round with the append CLI in `resistance-engine:recording-runs`: `--skill executing-plans --phase CHECKPOINT_REVIEW`, the round, the reviewer model and `--independence`, one `--finding` per finding with its kind (`weak-test`, `slip`, `plan-hole`, `spec-hole`, `real-bug`, `missed-caller`), and the record:

- one `--fault "<decision point> | <fault> | <caught, added or accepted> | <test, or the reason>"` per fault in the final record: the executor's and the reviewer's, after fixes;
- one `--mnc-test <id>` per must-not-change test the group wrote.

A later change to a recorded must-not-change test is logged with `--mnc-change "<id> | <reason>"`: the PR check warns about one with no reason, and code review judges the reason.
