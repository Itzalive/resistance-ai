# Inline path

Loaded by `executing-plans` for a plan that is one group with no trust-boundary change, or when the harness has no subagents.

## Inline fast path

A plan that is **one group** with **no trust-boundary change** runs inline: you carry out its tasks yourself, under the executor's rules in `references/implementer-prompt.md` (must-not-change tests first, tests after each task, a commit per task, forward only), and break the changed code as it says. Write code and tests with the edit and write tools, not shell heredocs, which mangle escapes.

Then one checkpoint covers the group: dispatch the checkpoint reviewer with `references/checkpoint-reviewer-prompt.md` and your fault record, handle its findings as `references/subagents.md` describes, and log it as `CHECKPOINT_REVIEW` with the record. Plan end runs in full.

Inline changes who writes the code, not the gates: the checkpoint, code review and survivability all run as on the subagent path. A plan that grows past one group or touches a trust boundary during execution leaves the fast path.

## Without subagents

On a harness with no subagents, run every plan inline, group by group, and run each checkpoint yourself: read the tests against the acceptance criteria with fresh eyes, and judge the faults as the checkpoint prompt says. A self-run checkpoint can't be logged as `CHECKPOINT_REVIEW`, which needs a fresh-context reviewer, so survivability finds no fault record and runs its mutation lane in full. Stop and ask rather than guess on a blocker, a gap that prevents starting, or a check that fails repeatedly.
