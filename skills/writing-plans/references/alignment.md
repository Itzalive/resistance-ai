# Alignment check

Loaded by `writing-plans` at step 10 for Medium and High plans, after the self-review.

For Medium and High plans, after self-review and its fixes are complete and before
the plan is approved, have an independent reviewer check the plan against the spec and
the repository. The reviewer checks **completeness and the per-task rule**: that
nothing the spec requires is missing, that every caller is in the sweep, and that
each task holds one behaviour. It does not judge length.

**Reviewer:** dispatch the `resistance-engine:auditor` agent, with `model` from the
recorded class (`opus` for Medium and High, or `reviewer_models` in
`.claude/resistance-engine.json` for the class). Its rubric is
`plan-document-reviewer-prompt.md` (beside SKILL.md, linked from its step 10). It never gets
this conversation. Round 2 and later go back to the same auditor with the plan diff;
start a new one only after a rewrite of the plan.

Give it the paths and evidence the rubric's inputs list: the work item, the final
spec (with its `## Decision log`, including any rows added by amendment), the final plan, the spec-ingestion
proof from step 1 (the shell command that read the spec, and its output), the pre-plan
verification output (state checks, caller-sweep searches and their output, pinning
asserts, entry-path count), the risk register, and the review-log entries for the
spec's reviews.

The reviewer must confirm:
- **Completeness:** every spec requirement and acceptance criterion maps to a task;
  the spec still meets the work item.
- **Callers:** the sweep table covers every caller, test, fake, mock and assert of
  each changed thing across all source directories, with literal edits; every commit
  stays green.
- **Per-task rule:** each task holds one behaviour and at most two core files plus
  tests (or is a stated atomic change); the plan touches at most two entry paths. The
  must-not-change task is exempt: it changes no production code (`references/testing.md` §4).
- **Execution-model fields:** tiers fit the tier rules; every "Reviewer looks at"
  item has a mutation and a killing test and sits in a checkpoint; every **Pinned by**
  names a real assert.
- **Reality:** file paths, signatures and commands match the repository evidence.
- **Decisions and trust:** the plan makes no High decision; every Low or Medium one is in `## Assumptions` with its class, evidence and cost of change; the trust-boundary table
  is present and complete when it applies.
- **Architecture** (where the repository has a model): the planned dependencies list
  matches what the tasks add, and the `check` output on the planned copy shows no breach
  outside the known gap. A new breach is `[REJECTED - PLAN DRIFT]`.

**Decision logic:** Do not proceed to execution until `[APPROVED]` is reached.
- `[APPROVED - READY FOR EXECUTION]` — complete, and every task meets the per-task rule.
- `[REJECTED - PLAN DRIFT]` — the plan misses or contradicts something the spec
  requires, misses callers, or breaks the per-task rule.
- `[REJECTED - SPEC INCOMPLETE]` — the spec fails the work item or leaves a decision open.

On `[APPROVED - READY FOR EXECUTION]`, add `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the plan's header, on a line of its own, in a commit after the approval. Code review takes the first commit that adds that line as the plan's baseline for Closed risks (`resistance-engine:assessing-risk`, closed risks); don't add it before the approval or edit it later.

Record the result with the append CLI described in the `resistance-engine:recording-runs` skill:
`--skill writing-plans --phase PLAN_REVIEW`, verdict `APPROVED` or `REJECTED`, the round
number, the auditor's model, `--independence fresh-context` and `--risk-class`. Put the reviewer's status line in
`--reason` and log each gate failure as a `--finding` (usually `plan-hole`,
`spec-hole` or `missed-caller`). If rejected, fix discrepancies, re-run verifications
and the Plan self-review, then return to the same reviewer.
