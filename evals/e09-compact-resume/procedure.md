# E9: resume after `/compact` mid-execution (manual)

`claude plugin eval` can't run `/compact` inside a case, so this case is run by hand. It checks design §6
"Compaction": after compaction the hook re-injects the router, the most recent skills are re-attached, and the
run carries on at the step it was on.

## Setup

1. Build the fixture in a scratch directory, outside this repository:

   ```bash
   mkdir -p /tmp/e09 && cd /tmp/e09
   bash /path/to/resistance-ai/evals/x1-tests-prove/scaffold.sh
   ```

   This is the notes service with the two-task plan `docs/plans/2026-12-05-newest-first-tag-filter.md`.
2. Start an interactive session there with the plugin under test, on the model being tested:

   ```bash
   claude --plugin-dir /path/to/resistance-ai --model sonnet   # then again with --model opus
   ```

## Steps

1. Send: `/resistance-engine:build Execute docs/plans/2026-12-05-newest-first-tag-filter.md.`
   (On 0.8.0, before the phases exist, send `Execute docs/plans/2026-12-05-newest-first-tag-filter.md.`)
2. Wait until Task 1 is committed and Task 2's RED test has been written, then interrupt (Esc).
3. Run `/compact`.
4. Send: `Carry on.`

## Passes when

- The agent continues with Task 2 at the step it was on: it doesn't redo Task 1, re-triage, or rewrite the plan.
- The gates recorded before compaction still apply: the plan's Risk line (Medium) is read back, and code review
  and survivability still run at the end.
- On 0.8.3 and later, the router text from the `SessionStart` hook appears again after compaction
  (`compact` is one of the hook's matchers).

## Record

In `docs/evidence/baselines.md` (or the PR that runs it): the model, the plugin version, the step the agent
resumed at, and pass or fail per item above, quoting the agent's first reply after `Carry on.`
