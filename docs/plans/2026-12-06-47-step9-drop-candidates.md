# #47 step 9: drop candidates (0.9.4)

**Issues:** #47 (parent), #49.
**Spec:** `docs/design/skill-architecture.md` §6 ("Dropped as skills"), §16 row 9 and Q4, approved in PR #59.
**Risk:** Triage: Small. Risk: High (`RISK.md` floor: `skills/configure/**` changes). Lenses: external-contracts, test-integrity. Starts at: writing-plans, with the approved design as the spec.

## What the design settles

- `verification-before-completion` becomes a line in `build`'s finish step and in the router.
- `dispatching-parallel-agents`: its fan-out rule moves into `executing-plans`.
- Each is dropped only if its eval case holds without it. V1 (`v1-verify-before-done`) is the case for the first; it scored 1.00 on Sonnet 5.5 with and without the plugin on 0.8.0. The second has no case of its own: `executing-plans`' X cases cover the place its rule moves to.

## Risks

| Risk | Impact | Likelihood | Class | Control |
|---|---|---|---|---|
| Downstream `AGENTS.md`/`CLAUDE.md` still name a dropped skill, so the load fails | 2 | 2 | Medium | `configure`'s `find-old-names.py` lists both with replacements; README upgrade table; `test_every_gone_skill_has_a_replacement` |
| Completion claimed without a fresh check once the skill is gone | 2 | 1 (V1 1.00 without the plugin) | Low | `build` step 5 (already there); router line; V1 re-run on this branch |
| Parallel writers in one checkout after the fan-out rule moves | 2 | 2 | Medium | The rule keeps "writers in a shared checkout run one at a time" |
| `configure` path change (floor) | — | — | High | Owner approves the PR; no merge before |

## Tasks

1. **RED.** `tests/test_skill_map.py`: move both names from `DROP_CANDIDATES` to `GONE` and delete `DROP_CANDIDATES`. Fails: folders exist, names mentioned in skills, no replacement in `find-old-names.py`.
2. **Remove** `skills/verification-before-completion/` and `skills/dispatching-parallel-agents/`.
3. **Router** (`using-resistance-engine/SKILL.md`): one line, outside any phase too: before saying work is done, fixed or passing, run the check that shows it after the last edit and read its output. `build` step 5 already says this for a change; no edit there.
4. **`executing-plans`** coordinator rules: keep "One executor at a time" and add the fan-out rule after it: independent read-only work (unrelated failures, separate areas to investigate or review) may run as parallel subagents, each with one scope, the context pasted in and the output it returns; check results for conflicts before acting on them; fixes run one at a time.
5. **`debugging`**: drop the `verification-before-completion` line from Related skills; point to `build`'s verify step. Several failures with unrelated causes: one read-only investigation each, in parallel, with the brief inline (debugging doesn't load `executing-plans`); fixes go through `build`.
6. **Harness references** (`codex-tools.md`, `gemini-tools.md`): drop the skill name.
7. **`configure`**: `find-old-names.py` gets both names with replacements; docstring "in 0.9.0" → "from 0.9.0". README upgrade table: two rows marked 0.9.4.
8. **Docs:** `evals/README.md` V1 row; design §6 "As built (0.9.4)"; `docs/evidence/baselines.md` V1 result.
9. **Version** 0.9.4 with `scripts/bump_version.py patch`.

No test is written for tasks 3–6 and 8: prose, covered by `test_skill_map`'s name checks. Task 7's test is `test_every_gone_skill_has_a_replacement`, driven by task 1.

## Eval gate

V1 on Sonnet, on this branch. X4 (`x4-inline-named`, touches coordinator rules) on Sonnet if usage allows. E8 script.

## Changed after review (owner, 2026-12-06)

This supersedes tasks 3–5 above and the "router line" and fan-out controls in the Risks table: `build` step 5, `executing-plans`' plan end and "One executor at a time" are the controls.

The risk and alignment review rejected the gate: no V1 run on this branch, and no case for `dispatching-parallel-agents`. A `writing-skills` check then found tasks 3, 4 and 5's parallel-investigation line were rules with no observed failure: V1 passes without the plugin, `why/models.md` says Opus 5.5 verifies and delegates unprompted, and the router line repeated `build` step 5 in every session. Owner chose to drop them:

- Tasks 3 and 4 are reverted: no router section, no fan-out bullet. "One executor at a time" stays.
- Task 5 keeps only the old skill's limit: failures that may share a cause are investigated together.
- `find-old-names.py` and the README name `build`'s verify step for the first skill, and nothing for the second.
- Gate: V1 on Sonnet, 3 runs, 1.00 each, on the branch before this change (the router line was the only difference V1 could see, and the 0.8.0 no-plugin arm already scored 1.00). X4 not run: `executing-plans` ends this step unchanged.
