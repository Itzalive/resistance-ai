# Self-review

Loaded by `writing-plans` at step 10 for every plan; the fork runs it.

After pre-plan verification, run this checklist in a conversation fork (the Agent tool with `subagent_type: fork`), started right after the plan is written while the context is cached. The fork edits nothing and returns its findings; you apply them. If forks are unavailable, run it in context.

1. **Placeholder scan** — verify no `TODO`, `TBD`, or hand-wavy instructions.
2. **RED / GREEN integrity** — confirm test-writing steps and implementation steps
   are separate and in the correct order.
3. **Dependency order** — verify the plan flows bottom-up from data to consumers.
4. **Per-task rule** — each task is one behaviour and touches at most two core files
   plus tests (or says why it is an atomic change); the plan touches at most two
   entry paths. The must-not-change task is exempt: it changes no production code
   (`references/testing.md` §4).
5. **Caller sweep** — every changed thing has a row per site, every row names a task,
   and every task lists the rows that move with it.
6. **Every commit green** — no task consumes something a later task adds.
7. **Tier, reviewer items and pinning** — every task has a tier, at least one
   "Reviewer looks at" item with a killing test, and a **Pinned by** entry wherever it
   adds no test for a moved behaviour; every item is in a checkpoint.
8. **Open decisions and assumptions** — no High one left open; every Low or Medium call is a row in `## Assumptions` with its class, its evidence or `none`, and what changing it costs; tasks cite the ids. A plan with no spec has the table.
9. **Trust boundary** — the table is present whenever untrusted input reaches a place that interprets it, and lists every such place.
10. **Reality check** — re-run the `Pre-plan verification` shell verifications for any steps you
    changed during self-review.
11. **Unhappy-path coverage** — confirm at least two failure-mode tests per task.
12. **Runbook completeness** — every manual infrastructure step has an explicit runbook entry.
13. **Test retention audit** — confirm every new test is marked Permanent or Temporary, and no Temporary test survives the final REFACTOR step unless it protects a deliberate contract.
14. **Convention sync** — if planned work changes a repository-wide convention, include updates to contributor instruction files (for example
`.github/copilot-instructions.md`, `AGENTS.md`, and `CLAUDE.md`) in the same plan.
15. **Planned dependencies** — where the repository has an architecture model, the list matches the tasks, every end maps to an element or is listed as not checked, and the `check` output shows no new breach.

Record the result with the append CLI (`--phase PLAN_SELF_REVIEW`, `--independence self`).

Fix issues inline. No need to re-review after fixing — just correct and move on.
If a spec requirement has no corresponding task, add the task.

After applying self-review fixes, re-run any affected verification from `Pre-plan verification` before dispatching the alignment check. If a fix changes commands, file paths, or artifact names, the relevant shell checks must be refreshed first.
