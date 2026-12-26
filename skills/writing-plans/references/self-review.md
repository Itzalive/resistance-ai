# Self-review

Loaded by `writing-plans` at step 10 for Medium and High plans, after `check-plan.py` passes; a fork runs it.

One pass, for what no script can check. Run it in a conversation fork (the Agent tool with `subagent_type: fork`) right after the plan is written, while the context is cached. The fork edits nothing and returns its findings; you apply them and move on. Don't loop: a second pass resamples, it doesn't converge. If forks are unavailable, run it in context.

It looks for:

1. **Decisions:** a decision the plan makes that is one of the four kinds the owner must see (it changes behaviour the spec doesn't settle, can't be undone cheaply, accepts a risk, or is cross-cutting); a timeout, retry, contract or fallback with no source; a design choice with no reason.
2. **Risk register:** a High row with no owner decision recorded (one the spec's decision log or accepted risks already decide counts as decided, and so does one that only restates the bug's own harm on the High fix route).
3. **Grounding:** a signature, field, file or command the plan relies on that the repository doesn't have, read again for anything changed since step 2.
4. **Callers:** a changed thing whose callers the plan doesn't name, searched in every directory with code in it.
5. **Tests:** a task whose **Tests** line wouldn't fail if the behaviour it covers broke, or that covers no failure mode; the per-task rule (the must-not-change task is exempt: it changes no production code, `references/testing.md` §4).
6. **Groups:** a group whose tasks don't share context, or a trust-boundary change sharing a group with unrelated work.
7. **Manual steps and boundaries:** a manual step with no runbook (`references/manual-steps.md`); a changed trust boundary whose table misses a place untrusted input reaches; a planned dependency that doesn't match the manifest or the lockfile (`references/dependencies.md`).
8. **Conventions:** a repository-wide convention the work changes with no task updating the contributor instruction files (`AGENTS.md`, `CLAUDE.md` and the like).

Record it with the append CLI (`--skill writing-plans --phase PLAN_SELF_REVIEW --independence self`), `PASS` when it found nothing and `FAIL` with its findings otherwise. Whether this pass earns its place is measured by #144's review-cost comparison: fewer bounces with it than without it.
