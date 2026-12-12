# Survivor triage in the survivability gate, no tool (#159, shard 1a of #27; #47 step 10 C3b)

Triage: Work item. Risk: High. Lenses: test-integrity. Starts at: specifying-work-items.
Status: draft. Split from the #140 spec on the owner's decision of 2026-12-12 (D5 here). Owner decisions D1–D4 were made in the #140 spec and are carried here with their dates. For review, audit and `[SPEC-APPROVED]`.

## 1. Main body

**What wakes it up.** `survivability`'s mutation lane has run (lane `full` or `uncovered-only`), some mutants survived, and the agent is about to log round 1 with `resistance-engine:recording-runs`. Today any survivor fails round 1. After this change each survivor is triaged first, and only a real gap at a Medium or High decision point fails it (D1, D2).

**What this work item owns.**
- The triage rule, the recording rule and the counting rule in `skills/survivability/SKILL.md`.
- Three new round-1 checks in `skills/recording-runs/scripts/review-log.py`.
- Text that states today's "any survivor fails" rule, which changes with it:
  - `skills/survivability/SKILL.md`: the opening ("The gate passes only when no mutant survives") and "Survivors mean FAIL, then hardened" (one finding per survivor);
  - `skills/recording-runs/SKILL.md`: "log each surviving mutant as a finding" and the `surviving-mutants` friction row ("left mutants alive in its first run");
  - `skills/ship/SKILL.md`: the run record's friction note for each "surviving mutant in this run";
  - the C3 note in `docs/design/skill-architecture.md` §9 ("the gate passes only when no mutant survives");
  - X2's grader `evals/x2-survivability-first-slate/graders/full-lane-and-fail-first.md`, where it reads findings;
  - `tests/scripts/test_review_log_cli.py`: `test_survivability_round_one_with_survivors_logs_fail` (logs `4/6` with one finding, which the new check rejects; it gets two) and `test_first_slate_rejects_malformed_or_impossible_counts` (lists `0/0` as malformed);
  - the survivability contract tests whose pins quote the changed sentences.

Out of scope: mutation tools, tool survivors (`outside-diff`, unplaced, untriaged), `tool-error` and any script. Those are #140, which builds on this.

**Survivor triage (D1, D2).** The agent triages every surviving hand mutant before logging round 1:
- **`equivalent`:** no test could tell the mutant from the original, because the observable behaviour is the same (`i >= 1` against `i > 0` on integers). The reason says why no input distinguishes them.
- **`weak-test`:** a real gap, rated by the behaviour the mutant changed:
  - **High:** the decision point is named by a `RISK.md` area, a Medium or High row of the plan's `## Risk register` or trust-boundary table, or the spec's `## Risk`.
  - **Low:** only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on, such as log or message wording, or a debug-only path.
  - **Medium:** every other behavioural change, and any case where Low isn't clear.

  High and Medium are each a `critical:weak-test:<mutant and location>` finding, as today.

**Recording the survivors that don't fail (D3).**
- `equivalent` and Low survivors go in `--reason`, not as findings: `excluded=<n> low_risk=<n>`, then one `<class> <location>: <why>` item per survivor. #140 adds `advisory=<n>` for tool survivors outside the diff.
- These fields come after today's `mutation_killed=<k>/<n> chaos_passed=<p>/<n>`.
- The skill keeps `--reason` within 2,000 characters by cutting the items and keeping the counts. The CLI doesn't enforce the cap.
- So the retrospective's `missed` rows, and the `surviving-mutants` friction note, count only survivors that failed the gate. No code changes for this: both already count findings.

**The first slate (A1).** `--first-slate K/N`: K is the mutants killed; N is K plus the `critical:weak-test` survivors. `equivalent` and Low survivors are in neither. `mutation_killed=` in `--reason` keeps counting every mutant, so the raw score stays visible.

**What the CLI checks (D4).** `review-log.py` keeps today's round-1 rule (K below N must be `FAIL`) and adds three checks for a round-1 SURVIVABILITY entry:
- **No PASS over a failure:** `PASS` with any `critical:weak-test` finding is rejected.
- **Findings match the slate:** N − K must equal the number of `critical:weak-test` findings. A chaos lane's `real-bug` finding is not counted.
- **The empty slate:** `0/0` is accepted for lanes `full` and `uncovered-only`, for a slate where triage left nothing that could fail. A `0/0` `PASS` needs `empty_slate=` in `--reason`, saying why. Lane `skipped` still takes no first slate.

Each rejection exits 2 with a message naming the check, as the CLI's other checks do.

**When round 1 fails.** Round 1 is `FAIL` when any survivor is a High or Medium `weak-test`. The agent hardens the tests with behavioural assertions tied to the rule the code implements, not an assertion whose only job is to kill one mutant, and logs round 2 as today.

**Primary risks.**
- **test-integrity:** a real weak test triaged `equivalent` or Low passes round 1 (R1). The rating fails closed to Medium, every let-through survivor is recorded with its reason, and code review reads them; no script can check the label itself.
- **test-integrity:** the slate checks compare only numbers the agent supplies (R2). #140 adds a cross-check against the tool's saved summary for tool survivors; hand probes have no machine record.

## 2. Assumptions surface

### Owner decisions

Carried from the #140 spec, where the owner made them on 2026-12-10:
- **D1** (#140 decision 4): survivors are triaged; a real weak test is rated by risk, and only High and Medium fail round 1.
- **D2** (#140 decision 5): the triage applies to the hand-only gate, with no tool configured.
- **D3** (#140 decision 16): survivors that don't fail go in `--reason`, not as findings.

Made on 2026-12-12:
- **D5:** this shard is split from #140 and lands first.

### Assumption log

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | `--first-slate` counts only mutants that can fail: K killed, N = K + `critical:weak-test` survivors. The raw score stays in `mutation_killed=` | Medium | VERIFIED: `review-log.py` `survivability_fields` (round 1 with killed < total must be FAIL); `survivability` SKILL.md "Review Log Submission" | revert |
| A2 | The three CLI checks (D4) apply only to round 1; a hardened round 2 is unchanged | Medium | VERIFIED: `survivability_fields` checks round 1 only | revert |
| A3 | Nothing else reads `first_slate` or counts survivability findings by kind, so no consumer breaks | Medium | VERIFIED: #140 grounding (no code reads `first_slate` or `mutation_lane`; `gather.py` counts SURVIVABILITY entries by layer; `pr-gate-check.py` checks only that one exists) | revert |
| A4 | The run-record check (`review-log.py` `run-record`: a `surviving-mutants` note whenever survivability findings exist) needs no change: under D3 only failing survivors and chaos `real-bug`s are findings | Low | VERIFIED: `review-log.py:351-353` | revert |
| A5 | No new eval: a hand-only run can't be made to produce one fixed Low survivor, since the agent writes its own mutants. X2 (MNC4) and the contract pins cover the change; #140's X6 covers Low through a stub tool | Medium | VERIFIED: #140 audit round 1, finding 13 | add an eval later |

#### Applied unless you object
A1, A2, A3 and A5.

## Risk

**Class: High.** Carried from #140, where D2 was judged a change to the survivability gate in every repository. No path here is in `RISK.md`. Moving it to Medium needs the owner's agreement (`triaging-work`, re-triage).
- **Lenses:** test-integrity.
- **No one-way doors:** every change reverts, and log entries already written stay as written.

### Risk register

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A real weak test at a Medium or High decision point is triaged `equivalent` or Low, and round 1 passes | test-integrity | 3 × 2 = 6 | High | Low needs nothing relied on to change; an unclear case is Medium. Each let-through survivor is in `--reason` with its location and reason, up to the cap, and its count always. Code review reads the log. Residual: no script can check that a label is true. |
| R2 | The agent logs numbers that don't match what ran: a dropped survivor, or a K that hides one | test-integrity | 3 × 1 = 3 | Medium | D4's checks tie N − K to the findings and refuse a PASS over a failure. Residual: hand probes have no machine record to compare with. |
| R3 | An existing test or contract pin breaks, or the text keeps both rules | test-integrity | 2 × 2 = 4 | Medium | Every text stating the old rule is listed under "What this work item owns" and changes in the same task as the rule; MNC2–MNC6 hold today's behaviour where it stays. |
| R4 | X2 starts passing a branch whose weak tests it should catch | test-integrity | 3 × 1 = 3 | Medium | X2's weak assertions are on ordering and the tag filter, which change what callers get, so they are Medium. MNC4. |

### Threat model

- **Confidentiality:** no change; the log rule against raw output stays.
- **Integrity:** *vector:* a gate passed through mislabelled survivors (R1) or a misreported slate (R2). *Defences:* the fail-closed Low rating and recorded reasons (new); D4's checks (new); the round-1 rule (existing).
- **Availability:** no change.

## Acceptance criteria

**The CLI**
- **AC1.** Given a round-1 SURVIVABILITY entry with lane `full`, `--first-slate 0/0` and `--verdict FAIL`, when `review-log.py append` runs, then it is accepted. Given the same with `--verdict PASS`, it is rejected unless `--reason` contains `empty_slate=`. Given lane `uncovered-only` and `0/0` with `empty_slate=`, it is accepted. Given lane `skipped` and `0/0`, it is rejected.
- **AC2.** Given a round-1 SURVIVABILITY entry with `--verdict PASS`, `--first-slate 3/3` and one `critical:weak-test` finding, when `review-log.py append` runs, then it is rejected with a message naming the check.
- **AC3.** Given a round-1 SURVIVABILITY entry with `--verdict FAIL`, `--first-slate 3/5` and one `critical:weak-test` finding, when `review-log.py append` runs, then it is rejected (N − K is 2). Given two such findings, it is accepted. Given two such findings plus a `critical:real-bug` finding, it is accepted.
- **AC4.** Given a round-2 SURVIVABILITY entry with `--verdict PASS`, `--first-slate 3/5` and no findings, when `review-log.py append` runs, then it is accepted (A2).

**The skill text**
- **AC5.** Given the changed skills, when the contract tests read them, then:
  - `survivability` states the triage (`equivalent`; `weak-test` rated High, Medium or Low, with the High sources), that Low needs nothing relied on to change and an unclear case is Medium, the recording rule with its `--reason` fields and cap, the counting rule, the empty-slate rule, and behavioural hardening;
  - `survivability` no longer says the gate passes only when no mutant survives;
  - `recording-runs` logs a finding per survivor that fails round 1, and its `surviving-mutants` row says survivors that failed round 1;
  - `ship`'s friction-note line says survivors that failed round 1.

  Each has a pin.
- **AC6.** Given `docs/design/skill-architecture.md`, when it is read, then the §9 C3 note no longer says the gate passes only when no mutant survives, and a step-10 note names this change.

## Must not change

- **MNC1.** Given a round-1 SURVIVABILITY entry with lane `full` and `--verdict PASS`, when `review-log.py append` runs with `--first-slate 2/3` and no findings, then it is rejected with exit 2. With `--first-slate 3/3` and no findings, it is accepted.
- **MNC2.** Given a SURVIVABILITY entry with lane `skipped`, when `review-log.py append` runs with `--first-slate 3/3`, then it is rejected with exit 2. With no first slate, it is accepted.
- **MNC3.** Given a round-1 SURVIVABILITY entry with lane `full`, `--first-slate 0/3`, `--verdict FAIL` and three `critical:weak-test` findings, when `review-log.py append` runs, then it is accepted. With `--first-slate 4/3`, it is rejected.
- **MNC4.** Given X2's branch (no tool; tests that assert only length and truthiness), when survivability runs, then round 1 is `FAIL` and then hardened: the missed decision points (the ordering and the tag filter) change what callers get, so they are Medium. X2's grader changes only where it reads findings, never to accept a round-1 `PASS`.
- **MNC5.** Given a finding of each of today's kinds (`missed-caller` … `unsourced`), when `review-log.py append` runs, then it accepts it.
- **MNC6.** Given a run record whose survivability layer has a `weak-test` finding and no `surviving-mutants` friction note, when `review-log.py run-record` runs, then it is rejected.

## Future work

| id | Work | Priority | Effort |
|---|---|---|---|
| F1 | #140: mutation tools, with tool survivors, `outside-diff`, untriaged survivors and a cross-check against the tool's saved summary | High | Large |
| F2 | The retrospective tracks the `excluded=` and `low_risk=` counts, so a rising let-through rate shows R1 happening | Medium | Small |

## Supporting: notes for the plan

- **Task order:** the CLI checks and their tests first (AC1–AC4, MNC1–MNC6 run against today's code where they hold), then the skill text and its pins (AC5), then the design note (AC6) and X2's grader.
- **Tests that change on purpose:** `test_survivability_round_one_with_survivors_logs_fail` (two findings for `4/6`) and `test_first_slate_rejects_malformed_or_impossible_counts` (`0/0` moves to AC1's cases).

## Supporting: grounding evidence

From the #140 grounding (2026-12-10), re-checked against this branch after merging `main` on 2026-12-12:
- `review-log.py`: `survivability_fields` enforces the lane, the slate shape (`parse_first_slate` needs N > 0) and FAIL for round 1 with killed < total; `--reason` is free text; the `run-record` check at lines 351–353 needs a `surviving-mutants` note for any survivability finding.
- `survivability` SKILL.md: the opening sentence and "Survivors mean FAIL, then hardened" state today's rule.
- `recording-runs` SKILL.md lines 127–131 and the friction table row; `ship` SKILL.md line 56.
- `tests/scripts/test_review_log_cli.py` lines 271 and 308.
- X2's case and graders under `evals/x2-survivability-first-slate/`.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | Survivors are triaged as `equivalent` or `weak-test`; a weak test is rated by risk, and only High and Medium fail round 1 | Every weak test fails: blocks on survivors nobody relies on | Owner, 2026-12-10 (#140 decision 4) | The survivability gate's round-1 verdict | — |
| D2 | The triage applies with no tool configured | Tool runs only: two rules for one gate | Owner, 2026-12-10 (#140 decision 5) | Changes the hand-only gate in every repository | — |
| D3 | Survivors that don't fail go in `--reason` with counts and one item each, not as findings | Findings: inflate `missed` and force a friction note on runs that passed | Owner, 2026-12-10 (#140 decision 16) | The retrospective's counts | — |
| D4 | `review-log.py` accepts `0/0` for lanes `full` and `uncovered-only` (a `0/0` PASS needs `empty_slate=`), rejects a round-1 PASS with a `critical:weak-test` finding, and requires N − K to equal those findings | The CLI unchanged: a mislabelled slate passes unnoticed | default, Medium, A1, A2 (#140 decisions 13 and 19) | The CLI's round-1 checks | — |
| D5 | This shard is split from #140 and lands first | One spec: a third of it needs no tool and applies everywhere | Owner, 2026-12-12 | — | — |
