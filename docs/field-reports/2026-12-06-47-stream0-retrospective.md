# Retrospective of #47 to stream 0 of step 10 (December 2026)

Source: this repository's own logs, on 0.9.4 to 0.9.5 of the plugin. `running-retrospectives` was run on item 47 at the end of PR #91 (stream 0 of the step-10 plan: eval and release prerequisites). It covers the three runs that have run records for #47 under the current schema:
- the step 9 build (High);
- the `writing-plans` split (`writing-skills`, Medium);
- stream 0 (build, Medium, 9 tasks).

The retrospective proposes and doesn't apply. The owner chose to keep its report here, as skill feedback, rather than as a local overlay.

## 1. Data

| Measure | Value |
|---|---|
| Runs | 3, all with friction notes |
| Friction notes | 7: 4 rejections, 2 owner overrides, 1 extra review round |
| Plan review | 4 entries, 3 rejected (the `writing-skills` run had none) |
| Code review | 4 entries, none rejected; 4 findings were `unsourced` claims |
| Self-review | 1 entry, 7 findings, all plan holes |
| Survivability | 5/5 mutants killed, chaos 1/1 (stream 0) |
| Risk calls overturned | 1 down: the risk assessor rated stream 0's plan High; the class stayed Medium |

## 2. Friction by class

| # | What happened | Class | Where it should have been caught |
|---|---|---|---|
| 1 | Step 9's plan review rejected the eval gate: V1 hadn't run, and `dispatching-parallel-agents` had no eval case | environmental (no sandbox for the first V1 run), logical (spec-hole) | The design, which listed no eval case per skill touched |
| 2 | The owner dropped the router line and fan-out rule instead of moving them as design §6 said | ambiguity | The design, which moved rules with no observed failure |
| 3 | The `writing-plans` split dropped Tabula Rasa, but the auditor's gate 2 still required it; the caller-sweep condition left out behaviour changes | logical (missed caller), procedural | The plan's caller sweep. The sweep condition has since been fixed (`skills/writing-plans/SKILL.md`) |
| 4 | Stream 0's Task 4 bundled six graders, and its real-trace gate ran E7, which exercises neither E4 nor T3 | logical (plan-hole, weak-test) | Plan self-review, which found 7 holes but not these two |
| 5 | Stream 0's plan review took three rounds; round 2 was rejected only for stale task numbers | procedural | A round was rejected for a minor slip alone |
| 6 | The risk assessor rated stream 0's plan High: keyword regexes for R4 and E7 would pass reviews that flag nothing | logical (weak-test) | Self-review flagged the R4 regex but under-corrected |
| 7 | The owner moved the grader notes from `evals/README.md` to `evals/GRADERS.md` | ambiguity | Nothing says where eval grader notes go |

## 3. Findings

### F1. Removing a rule doesn't trigger a search for what depends on it

Two runs missed callers that review then caught:
- the split's dropped Tabula Rasa, still required by the auditor's gate 2;
- stream 0's scaffolds whose fixtures already ship a `.gitignore`.

The caller sweep looks for code callers. A rule, gate or verdict token referred to by another skill or agent isn't treated as a caller, and neither is a fixture that already holds the file a change writes.

### F2. Eval gates name a case, not the thing it tests

Two runs had their eval gate rejected:
- step 9: V1 hadn't run on the branch, and one skill had no case;
- stream 0: the gate ran E7, which doesn't exercise the two graders it was meant to prove.

A gate that ran but didn't cover what changed proves nothing.

### F3. As-built and design notes make claims without a source

Four `unsourced` code-review findings appeared across two runs, for example:
- a V1 result that `baselines.md` didn't hold;
- Opus 5 findings attributed to Opus 5.5.

### F4. Regex graders were weak at every review layer (one run)

In stream 0, self-review, plan review, the risk assessor and code review each found weak-test problems in the T3, R4 and E7 graders. The T3 pattern needed two more rounds after the plan was approved:
- one from the real-trace gate (a command on its own line);
- one from code review (path shapes, `--cached`, `-n`).

Samples written from imagination missed real command shapes, and only a real trace showed them.

### F5. One-item retrospectives leave nothing behind (process gap)

A retrospective of one item writes no run record and files nothing, so its report exists only in the conversation that ran it. This report is here because the owner asked where it would go.

### F6. A judge sees almost none of a run (harness, found by stream 0)

While gating stream 0, `claude plugin eval` (CLI 2.1.337) turned out to give an `llm` grader with `focus: trace` only the first 12 and last 12 trace events. A run has over a thousand. 55 graders are exposed, and several of #67's "judge misses" are this. It is tracked in #92. It matters here because it means eval scores used as gates in earlier runs were partly harness artefacts.

## 4. Recommendations

1. **`writing-plans` caller sweep** (stream A, A2 or A3). When a task removes, renames or narrows a rule, section, gate or verdict token in a skill or agent, grep `skills/`, `agents/`, `hooks/` and `evals/` for it. Give each hit a sweep row with its fate. When a task changes what a scaffold or fixture writes, add a row for a fixture where the file already exists.
2. **`writing-plans` eval gates** (stream A). For each skill or grader a plan changes, the gate names a case that exercises it, says which grader each assertion covers, and records the run in `docs/evidence/baselines.md`.
3. **As-built claims cite their source.** An eval result, model finding or run count in an as-built or design note cites a `baselines.md` row, a commit or a review-log entry. A claim with nothing to cite is left out.
4. **Grader samples come from real traces** (`evals/GRADERS.md`). A grader isn't done until it has been applied to at least one real run trace, and each trace line it was fixed against is kept as a sample.
5. **Keep one-item retrospective reports.** `ship` should save the report (here, `docs/field-reports/`; downstream, wherever the overlay says) or comment it on the work item, so the owner's choice isn't the only record.
6. **Slips alone don't cost a review round.** An auditor round whose only findings are minor slips could return "approved once these are fixed" with the list. Report this; propose it if it recurs.

Not proposed, one run each:
- the inline path used for a 9-task plan (limit 3) with no checkpoint reviews;
- a commit made with a failing test, then amended.
