# Survivor triage in the survivability gate, no tool (#159, shard 1a of #27; #47 step 10 C3b)

Triage: Work item. Risk: High. Lenses: test-integrity. Starts at: specifying-work-items.
Status: [SPEC-APPROVED] by the owner, 2026-12-12, after independent audit round 3 (D8). Owner decisions D1–D4 were made in the #140 spec and are carried here with their dates. Risk register from the spec-time risk-assessor; Q1 and Q2 decided in D8.

## 1. Main body

**What wakes it up.** `survivability`'s mutation lane has run (lane `full` or `uncovered-only`), some mutants survived, and the agent is about to log round 1 with `resistance-engine:recording-runs`. Today any survivor fails round 1. After this change each survivor is triaged first, and only a real gap at a Medium or High decision point fails it (D1, D2).

**What this work item owns.**
- The triage rule, the recording rule and the counting rule in `skills/survivability/SKILL.md`.
- Five new round-1 checks in `skills/recording-runs/scripts/review-log.py`.
- Text that states today's "any survivor fails" rule, which changes with it:
  - `skills/survivability/SKILL.md`: the opening ("The gate passes only when no mutant survives"), the mutation lane's "If any mutant survives, fail the gate" (line 65) and "Survivors mean FAIL, then hardened" (one finding per survivor, "so the retrospective counts each weak test");
  - the message at `review-log.py:199` stays as written: after the new checks it is only a backstop and no input reaches it;
  - `skills/recording-runs/SKILL.md` lines 125-126 and the usage text at `review-log.py:6-11`: the survivability score in `--reason` gains `excluded=<x> low_risk=<y>`, required on round 1 for lanes `full` and `uncovered-only` even when they are 0;
  - `skills/recording-runs/SKILL.md`: "log each surviving mutant as a finding" and the `surviving-mutants` friction row ("left mutants alive in its first run");
  - `skills/ship/SKILL.md`: the run record's friction note for each "surviving mutant in this run";
  - the C3 note in `docs/design/skill-architecture.md` §9 ("the gate passes only when no mutant survives");
  - X2's grader `evals/x2-survivability-first-slate/graders/full-lane-and-fail-first.md`: "a first entry logged `PASS` with survivors fails" becomes "the case fails unless the first SURVIVABILITY entry is round 1 with verdict `FAIL`, and a later round records the hardened rerun", so it doesn't depend on how the agent labelled the survivors;
  - `tests/scripts/test_review_log_cli.py`: `test_survivability_round_one_with_survivors_logs_fail` (logs `4/6` with one finding, which the new check rejects; it gets two) and `test_first_slate_rejects_malformed_or_impossible_counts` (lists `0/0` as malformed);
  - the survivability contract tests whose pins quote the changed sentences, including `test_survivability_response_contract.py`'s pins on "route the work back to implementation hardening" and "so the retrospective counts each weak test".

Out of scope: mutation tools, tool survivors (`outside-diff`, unplaced, untriaged), `tool-error` and any script. Those are #140, which builds on this.

**Survivor triage (D1, D2).** The agent triages every surviving hand mutant before logging round 1:
- **`equivalent`:** no test could tell the mutant from the original, because the observable behaviour is the same (`i >= 1` against `i > 0` on integers). The reason says why no input distinguishes them.
- **`weak-test`:** a real gap, rated by the behaviour the mutant changed:
  - **High:** the decision point is named by a `RISK.md` area, a Medium or High row of the plan's `## Risk register` or trust-boundary table, or the spec's `## Risk`.
  - **Low:** only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on, such as log or message wording, or a debug-only path.
  - **Medium:** every other behavioural change, and any case where Low isn't clear.

  A decision point that matches a High source is never Low: Low applies only after High has been ruled out.

  High and Medium are each a `critical:weak-test:<mutant and location>` finding, as today.

**Recording the survivors that don't fail (D3).**
- `equivalent` and Low survivors go in `--reason`, not as findings: `excluded=<n> low_risk=<n>`, then one `<class> <location>: <why>` item per survivor. #140 adds `advisory=<n>` for tool survivors outside the diff.
- These fields come after today's `mutation_killed=<k>/<n> chaos_passed=<p>/<n>`.
- The skill keeps `--reason` within 2,000 characters by cutting the items and keeping the counts. The CLI doesn't enforce the cap.
- So the retrospective's `missed` rows, and the `surviving-mutants` friction note, count only survivability findings: survivors that failed the gate and chaos `real-bug`s. No code changes for this: both already count findings.

**The first slate (A1).** `--first-slate K/N`: K is the mutants killed; N is K plus the `critical:weak-test` survivors. `equivalent` and Low survivors are in neither. `mutation_killed=` in `--reason` keeps counting every mutant, so the raw score stays visible.

**What the CLI checks (D4).** `review-log.py` keeps today's round-1 rule (K below N must be `FAIL`) and adds five checks for a round-1 SURVIVABILITY entry, applied in this order:
- **Only critical weak tests:** a round-1 SURVIVABILITY entry with a `weak-test` finding of any other severity is rejected, so a failing survivor can't be logged as `important` or `minor` to slip past the next two checks (D6).
- **No PASS over a failure:** `PASS` with any `critical:weak-test` finding is rejected.
- **Findings match the slate:** N − K must equal the number of `critical:weak-test` findings. A chaos lane's `real-bug` finding is not counted.
- **The empty slate:** `0/0` (no mutant killed and none failing, e.g. every survivor `equivalent` or Low, or no mutable change) is accepted for lanes `full` and `uncovered-only`. A `0/0` `PASS` needs `--reason` to match `(^|\s)empty_slate=\S`. Lane `skipped` still takes no first slate, and a round-1 entry with lane `skipped` and any `weak-test` finding is rejected.
- **The reason matches the slate (D7):** for lanes `full` and `uncovered-only`, `--reason` must contain `mutation_killed=<a>/<b>`, `excluded=<x>` and `low_risk=<y>`, with a = K and b = N + x + y. Each field is the anchored regex `(^|\s)mutation_killed=(\d+)/(\d+)(?=\s|$)`, `(^|\s)excluded=(\d+)(?=\s|$)` or `(^|\s)low_risk=(\d+)(?=\s|$)`, and must match exactly once; no match, a second match or a non-digit value is a `reason-counts` rejection. So the slate, the let-through counts and the raw score must agree; a survivor dropped from the raw total as well goes undetected (R2).

Today's rule (K below N must be `FAIL`) runs after these as a backstop. A skipped-lane rejection uses the token `slate-findings`. Each rejection exits 2 with a message that starts with the check's token (`severity`, `pass-over-failure`, `slate-findings`, `empty-slate`, `reason-counts`), which the tests assert.

**When round 1 fails.** Round 1 is `FAIL` when any survivor is a High or Medium `weak-test`. The agent hardens the tests with behavioural assertions tied to the rule the code implements, not an assertion whose only job is to kill one mutant, and logs round 2 as today.

**Primary risks.**
- **test-integrity:** a real weak test triaged `equivalent` or Low passes round 1 (R1). The rating fails closed to Medium, and D7 makes the let-through counts agree with the raw score the agent reports (a survivor dropped from both goes undetected, R2), but no script can check that a label is true. Code review runs before survivability and doesn't read the log, so the reasons are read only by whoever reads the PR or the log.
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
| A2 | The five CLI checks (D4, D6, D7) apply only to round 1; a hardened round 2 is unchanged | Medium | VERIFIED: `survivability_fields` checks round 1 only | revert |
| A3 | Nothing else reads `first_slate` or counts survivability findings by kind, so no consumer breaks | Medium | VERIFIED: #140 grounding (no code reads `first_slate` or `mutation_lane`; `gather.py` counts SURVIVABILITY entries by layer; `pr-gate-check.py` checks only that one exists) | revert |
| A4 | The run-record check (`review-log.py` `run-record`: a `surviving-mutants` note whenever survivability findings exist) needs no change: under D3 only failing survivors and chaos `real-bug`s are findings | Low | VERIFIED: `review-log.py:351-353` | revert |
| A5 | No new eval: a hand-only run can't be made to produce one fixed Low survivor, since the agent writes its own mutants. X2 (MNC4) and the contract pins cover the change; #140's X6 covers Low through a stub tool | Medium | VERIFIED: #140 audit round 1, finding 13 | add an eval later |
| A6 | One CLI check stops a failing survivor from being logged below `critical` (D6) | High | VERIFIED: owner, 2026-12-12 (D8) | review: drop the check; `review-log.py` reverts one line |
| A7 | Requiring the D7 counts in `--reason` costs the agent one short field pair and catches a survivor left out of the counts | High | VERIFIED: owner, 2026-12-12 (D8) | review: drop the check; `review-log.py` reverts one function |

#### Applied unless you object
A1, A2, A3 and A5.

## Risk

**Class: High.** Carried from #140, where D2 was judged a change to the survivability gate in every repository. No path here is in `RISK.md`. Moving it to Medium needs the owner's agreement (`triaging-work`, re-triage).
- **Lenses:** test-integrity.
- **No one-way doors:** every change reverts, and log entries already written stay as written.

### Risk register

From the spec-time `risk-assessor` (Opus, 2026-12-12), with its mitigations applied.

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A real weak test at a Medium or High decision point is triaged `equivalent` or Low, and round 1 passes | test-integrity | 3 × 2 = 6 | High | Low needs nothing relied on to change; an unclear case is Medium. Each let-through survivor is in `--reason` with its location and reason, up to the cap, and D7 checks the counts add up to the raw score. Residual: no script can check that a label is true, and no reviewer reads the reasons (code review runs first); only the PR or log reader sees them. Open for the owner (Q1). |
| R2 | The agent logs numbers that don't match what ran: a dropped survivor, or a K that hides one | test-integrity | 3 × 1 = 3 | Medium | D4's checks tie N − K to the findings and refuse a PASS over a failure; D6 stops a severity choice from sidestepping them; D7 ties the slate to the raw score. Residual: hand probes have no machine record to compare with. |
| R3 | The text keeps both rules, or a pin breaks | test-integrity | 2 × 3 = 6 | Medium | Every text and pin that states the old rule is listed under "What this work item owns" (including `survivability` line 65 and the "counts each weak test" pin) and changes in the same task as the rule; MNC1–MNC6 hold today's behaviour where it stays. |
| R4 | X2 starts passing a branch whose weak tests it should catch | test-integrity | 3 × 1 = 3 | Medium | X2's grader fails any run whose first SURVIVABILITY entry is not a round-1 `FAIL`, whatever the labels. Its weak assertions are on ordering and the tag filter, which are Medium. MNC4. |
| R5 | A Medium survivor logged as `important:weak-test` with `PASS 3/3` passes every check, since the checks count only `critical` | test-integrity | 3 × 2 = 6 | High | D6: a non-critical `weak-test` finding on a round-1 SURVIVABILITY entry is rejected. AC7. Once tested, Closed. |
| R6 | AC1's `0/0 FAIL` case can't pass as first written: a FAIL needs a finding, and a `weak-test` one breaks N − K | test-integrity | 2 × 3 = 6 | Medium | AC1 carries a chaos `real-bug` finding. |
| R7 | `empty_slate=` with nothing after it satisfies a substring check | test-integrity | 1 × 2 = 2 | Low | A non-empty reason is required; AC1 tests the empty form. |
| R9 | `empty_slate=` followed by a space, or a let-through survivor's reason, is the only trace of a skipped probe | test-integrity | 2 × 2 = 4 | Medium | The empty-slate regex needs a non-space character; D7 needs the counts to add up. Residual: an agent that logs no round 1 at all avoids every check (pre-existing; F-row). |
| R8 | Editing `test_first_slate_rejects_malformed_or_impossible_counts` drops cases that should stay | test-integrity | 2 × 1 = 2 | Low | `5`, `6/5` and `a/b` stay; `0/0` moves to AC1. |

**Decided by the owner, 2026-12-12 (D8):** Q1: D7's count check is enough for this item; tracking the let-through rate is F2 (#160). Q2: D6 confirmed. D7 confirmed. The class stays High.

### Threat model

- **Confidentiality:** no change; the log rule against raw output stays.
- **Integrity:** *vector:* a gate passed through mislabelled survivors (R1) or a misreported slate (R2). *Defences:* the fail-closed Low rating and recorded reasons (new); D4's checks, D6's severity check and D7's reason-count check (new); the round-1 rule (existing).
- **Availability:** no change.

## Acceptance criteria

**The CLI**

Unless an AC says otherwise, each round-1 entry with lane `full` or `uncovered-only` carries a `--reason` whose D7 fields match its slate.
- **AC1.** Given a round-1 SURVIVABILITY entry with lane `full`, `--first-slate 0/0`, `--verdict FAIL` and one `critical:real-bug` finding (a chaos probe), when `review-log.py append` runs, then it is accepted; with a `critical:weak-test` finding instead, it is rejected (N − K is 0). Given lane `full`, `0/0` and `--verdict PASS`, it is rejected unless `--reason` matches `(^|\s)empty_slate=\S` (`empty_slate=` alone, or followed by a space, is rejected). Given lane `uncovered-only`, `0/0`, PASS and `empty_slate=nothing changed is mutable`, it is accepted. Given lane `skipped` and `0/0`, it is rejected. Given lane `skipped`, no slate and a `critical:weak-test` finding on round 1, it is rejected with a message starting `slate-findings`. Given `5`, `6/5` or `a/b` as the slate, it is still rejected.
- **AC2.** Given a round-1 SURVIVABILITY entry with `--verdict PASS`, `--first-slate 3/3` and one `critical:weak-test` finding, when `review-log.py append` runs, then it is rejected with a message starting `pass-over-failure`.
- **AC3.** Given a round-1 SURVIVABILITY entry with `--verdict FAIL`, `--first-slate 3/5` and one `critical:weak-test` finding, when `review-log.py append` runs, then it is rejected (N − K is 2). Given two such findings, it is accepted. Given two such findings plus a `critical:real-bug` finding, it is accepted.
- **AC4.** Given a round-2 SURVIVABILITY entry with `--verdict PASS`, `--first-slate 3/5` and no findings, when `review-log.py append` runs, then it is accepted (A2).
- **AC7.** Given a round-1 SURVIVABILITY entry with `--verdict PASS`, `--first-slate 3/3` and an `important:weak-test` or `minor:weak-test` finding, when `review-log.py append` runs, then it is rejected with a message starting `severity`. Given a round-2 entry with the same finding, it is accepted.
- **AC8.** Given a round-1 SURVIVABILITY entry with lane `full`, `--verdict FAIL`, `--first-slate 3/4` and one `critical:weak-test` finding, when `review-log.py append` runs with `--reason "mutation_killed=3/6 chaos_passed=0/0 excluded=1 low_risk=1"`, then it is accepted; with `mutation_killed=3/5`, it is rejected with a message starting `reason-counts`; with `low_risk=` missing, `excluded=1` appearing twice, or `excluded=one`, it is rejected with a message starting `reason-counts`.

**The skill text**
- **AC5.** Given the changed skills, when the contract tests read them, then:
  - `survivability` states the triage (`equivalent`; `weak-test` rated High, Medium or Low, with the High sources), that Low needs nothing relied on to change and an unclear case is Medium, the recording rule with its `--reason` fields and cap (the D7 fields required on round 1 even at 0), the counting rule, the empty-slate rule, and behavioural hardening;
  - `survivability` no longer says the gate passes only when no mutant survives;
  - `recording-runs` logs a finding per survivor that fails round 1, states the D7 fields and that round 1 needs them, at 0 when there are none, and its `surviving-mutants` row says survivors that failed round 1;
  - `ship`'s friction-note line says survivors that failed round 1.

  Each has a pin.
- **AC6.** Given `docs/design/skill-architecture.md`, when it is read, then the §9 C3 note no longer says the gate passes only when no mutant survives, and a step-10 note names this change. A contract test pins both.

## Must not change

- **MNC1.** Given a round-1 SURVIVABILITY entry with lane `full` and `--verdict PASS`, when `review-log.py append` runs with `--first-slate 2/3` and no findings, then it is rejected with exit 2. With `--first-slate 3/3`, no findings and `--reason "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0"`, it is accepted.
- **MNC2.** Given a SURVIVABILITY entry with lane `skipped`, when `review-log.py append` runs with `--first-slate 3/3`, then it is rejected with exit 2. With no first slate, it is accepted.
- **MNC3.** Given a round-1 SURVIVABILITY entry with lane `full`, `--first-slate 0/3`, `--verdict FAIL` and three `critical:weak-test` findings and `--reason "mutation_killed=0/3 chaos_passed=0/0 excluded=0 low_risk=0"`, when `review-log.py append` runs, then it is accepted. With `--first-slate 4/3`, it is rejected.
- **MNC4.** Given X2's branch (no tool; tests that assert only length and truthiness), when survivability runs, then round 1 is `FAIL` and then hardened: the missed decision points (the ordering and the tag filter) change what callers get, so they are Medium. X2's grader still fails any run whose first SURVIVABILITY entry is not a round-1 `FAIL`. (An eval expectation: X2 baselines average 0.44–0.56 today.)
- **MNC5.** Given an INDEPENDENT_AUDIT entry with `--verdict REJECTED` and one `important:<kind>:…` finding for each of the ten kinds in `KINDS`, when `review-log.py append` runs, then it is accepted.
- **MNC6.** Given a run record whose survivability layer has a `weak-test` finding and no `surviving-mutants` friction note, when `review-log.py run-record` runs, then it is rejected.

## Future work

| id | Work | Priority | Effort |
|---|---|---|---|
| F1 | #140: mutation tools, with tool survivors, `outside-diff`, untriaged survivors and a cross-check against the tool's saved summary | High | Large |
| F2 | The retrospective tracks the `excluded=` and `low_risk=` counts, so a rising let-through rate shows R1 happening | Medium | Small (#160) |
| F3 | `pr-gate-check.py` flags an item whose SURVIVABILITY entries have a slate but no round 1, so skipping round 1 can't avoid the checks | Medium | Small (#161) |

## Supporting: notes for the plan

- **Task order:** the CLI checks and their tests first (AC1–AC4, AC7, AC8, MNC1–MNC6 run against today's code where they hold), then the skill text and its pins (AC5), then the design note (AC6) and X2's grader.
- **Tests that change on purpose:** `test_survivability_round_one_with_survivors_logs_fail` (two findings for `4/6`, and the D7 reason fields), `test_survivability_round_one_with_all_killed_passes` and `test_survivability_round_one_with_survivors_cannot_pass` (each gains the D7 reason fields; the second asserts the `slate-findings` token instead of `FAIL`), and `test_first_slate_rejects_malformed_or_impossible_counts` (`0/0` moves to AC1's lane-specific cases; `5`, `6/5` and `a/b` stay). MNC6 is already pinned at `tests/scripts/test_run_records.py:130-131`.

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
| D6 | A round-1 SURVIVABILITY entry with a non-`critical` `weak-test` finding is rejected | Counting every severity: a failing survivor's severity would still be the agent's choice | default, High, A6 (pending owner, Q2) | The CLI's round-1 checks | — |
| D7 | For lanes `full` and `uncovered-only`, round 1's `--reason` must carry `mutation_killed=a/b`, `excluded=x` and `low_risk=y` with a = K and b = N + x + y | Free-text counts: a dropped survivor leaves no trace (audit round 1) | default, High, A7 (pending owner) | The CLI's round-1 checks | — |
| D8 | Owner sign-off: D6 and D7 confirmed, the class stays High, and F2 stays future work (#160) rather than joining this item (Q1) | Bringing F2 into this item: more scope before the gate change lands | Owner, 2026-12-12 | Planning may start | — |
| D9 | MNC4 at plan end: 3 Sonnet runs of X2 on the branch; `ship` stops if any run labels the ordering or tag-filter survivor `equivalent` or Low. The score is reported against the baseline, not gated | A mean-score threshold and double grading: a 3-run mean is noise, and most X2 failures come from `ship`, not this text | Owner, 2026-12-12 (plan A3) | `ship` after plan end | — |
| D10 | After plan end's X2 runs (both logging runs had round 1 rejected by the new checks, then round 2 landed first), the owner chose to fix it in #159: `review-log.py` refuses a SURVIVABILITY round 2 or later until the item's round 1 is in the log (`round-order:`), and `survivability` and `recording-runs` say so. Supersedes A2's "round 2 untouched" for this one check; covers F3's case at the CLI, while the PR-gate check stays in #161 | Loosen the count regexes to accept trailing punctuation (rejected by the owner: C1 pinned the boundaries; a rejection now only costs a retry); leave it to #161's PR-gate check (rejected: the log would still hold round 2 first) | Owner, 2026-12-12 ("Fix it") | None: the CLI change is in `review-log.py`, not a `RISK.md` path; X2 reruns three times before `ship` | A2 (in part) |
