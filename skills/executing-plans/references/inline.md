# Inline path

Loaded by `executing-plans` for a plan with three tasks or fewer and no trust-boundary change, or when the harness has no subagents.

## Inline fast path

A plan with **three tasks or fewer** and **no trust-boundary change** may run inline: the coordinator executes the tasks itself, following the same hygiene rules as an executor (`references/implementer-prompt.md`), with one commit per task. Inline, two of them matter most: write code and tests with the edit and write tools, not shell heredocs, which mangle escapes; and run each task's RED tests in a command of their own and read the failure before writing the code, since a command that also writes the code runs on before you've seen the failure.

Then, before plan end, one review covers all the tasks: dispatch the checkpoint reviewer with every task's "Reviewer looks at" items, including a **mutation** per item on a scratch copy, and handle its findings as `references/subagents.md` describes under "Handling findings". Log it as `CHECKPOINT_REVIEW`. Plan end runs in full, and survivability runs its mutation lane in full because no checkpoint ran during execution.

Inline changes who writes the code, not the gates: the end review, code review and survivability all run as on the subagent path. A plan that grows past three tasks or touches a trust boundary during execution leaves the fast path.

## Without subagents

On a harness with no subagents, run every plan inline, whatever its size:

1. Read the plan and review it critically. Raise questions or concerns with the owner before starting.
2. For each task: mark it in progress, follow each step exactly, run the verifications it gives, and mark it complete.
3. Run the checkpoint reviews yourself at the points the plan's **Checkpoints** table names, with a mutation per "Reviewer looks at" item on a scratch copy.
4. Then run plan end as SKILL.md says.

Stop and ask rather than guess when you hit a blocker (a missing dependency, a test that fails, an unclear instruction), when the plan has a gap that prevents starting, or when a verification fails repeatedly. Go back to step 1 when the owner updates the plan or the approach needs rethinking.
