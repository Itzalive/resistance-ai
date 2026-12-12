# Survivor triage in the survivability gate Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Survivors of the hand mutation slate are triaged, only High and Medium weak tests fail round 1, and `review-log.py` checks that the slate, the findings, the verdict and the `--reason` counts agree.

**Architecture:** No architecture model in this repository (no `docs/architecture`). The CLI change is confined to `survivability_fields` in `skills/recording-runs/scripts/review-log.py`, with one new helper for round-1 checks and one for the reason counts. The rest is skill and design text, an eval grader, and contract pins.

**Tech Stack:** Python 3 standard library (`argparse`, `re`), pytest, Markdown skills.

**Spec:** `docs/specs/2026-12-12-159-survivor-triage.md` — decisions applied: D1, D2, D3, D4, D6, D7, D8, D9

**Open decisions:** none (A3 decided by the owner as spec D9) — assumptions: A1–A6 in `## Assumptions`

**Size:** 7 tasks, 2 entry paths (`review-log.py append`; the `survivability` skill), 1,076 lines (reported, not a target)

**Trust boundary:** changed — model-written `--reason` and `--finding` now decide round-1 acceptance through fixed, linear regexes; see the Trust-boundary table.

**Risk:** High — lenses: test-integrity, correctness, ai-and-model

### Risk & Confidence Assessment

**Confidence:** 90% — the CLI change is small and fully specified; the unknown is how agents follow the new triage text (X2 at plan end).

**Complexity Risk:** Medium — five round-1 checks share one entry path and must run in the spec's order, so a reorder changes which token a rejection carries.

**Environmental Risk:** Low — standard library only, existing CLI test harness; no network or external services.

**Main failure modes:** P1 (an agent mislabels a weak test as Low), P2 (the backstop loses its only test), P3 (a non-PASS verdict gets around the checks), P5 (old and new rule both survive in the text).

**Unknown variables:**
- Whether X2's pass rate holds under the new wording (an eval expectation, MNC4); A3 records how it is judged.

---

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | The round-1 checks live in a new `round_one_checks(findings, verdict, slate, reason)` (reason added in Task 3) called from `survivability_fields`, which gains a `findings` parameter; `build_entry` passes the parsed findings | Low | `review-log.py:184` (`survivability_fields`), `:211` (findings parsed before it), `:231` (the only caller) | Task 2's GREEN moves; tests unchanged |
| A2 | New CLI tests go in `tests/scripts/test_review_log_cli.py` beside today's survivability tests, using its `run` and `survivability_args` helpers; new text pins go in a new `tests/scripts/test_survivor_triage_contract.py` | Low | `tests/scripts/test_review_log_cli.py:17,239` | Test file paths only |
| A3 | MNC4 is judged at plan end as spec D9 (owner, 2026-12-12): 3 Sonnet runs of X2 on the branch; `ship` stops if any run labels the ordering or tag-filter survivor `equivalent` or Low. The score is reported against the baseline (mean 0.44–0.56), not gated | High | spec D9; `docs/evidence/baselines.md` X2 rows | Plan end only; no task changes |
| A4 | `pass-over-failure` and `empty-slate` fire on any non-`FAIL` round-1 verdict, not only `PASS`, since `VERDICTS` also allows `APPROVED` and `REJECTED` on SURVIVABILITY | Medium | `review-log.py:79` (`VERDICTS`); risk register P3 | Two conditions and two test cases revert |
| A5 | On a skipped lane, an `important` or `minor` `weak-test` finding gets the `severity` token (the spec's order runs severity first); only a `critical` one gets `slate-findings` | Low | spec, "applied in this order" | One test's expected token |
| A6 | `tests/scripts/test_ship_mnc.py` freezes `ship`'s Step 1b by SHA-256 (#93 MNC2, merged); Task 6's spec-required friction-note edit sits in that section, so the hash is re-frozen over the new text, with a comment naming #159 | Low | `test_ship_mnc.py:14`; found by Task 6's executor (PLAN_HOLE) | One frozen hash |

Medium assumptions applied unless you object: A4. A3 is the owner's decision, spec D9.

## Risk register

From the plan-time `risk-assessor` (Opus, 2026-12-12). Class High, unchanged from triage; lenses test-integrity, correctness, ai-and-model.

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| P1 | (Spec R1.) A real weak test labelled `equivalent` or Low passes round 1; the only behavioural check is X2 at plan end | ai-and-model, test-integrity | 3 × 2 = 6 | High | Owner accepted the residual (spec D8). Plan end applies D9: a mislabelled X2 survivor stops `ship` |
| P2 | Rewriting `test_survivability_round_one_with_survivors_cannot_pass` drops the only test of the K < N backstop | test-integrity | 2 × 3 = 6 | Medium | The backstop is unreachable by construction: any non-FAIL round 1 with K < N fails `pass-over-failure` or `slate-findings` first. The spec keeps it as dead code; Task 2's `APPROVED` case pins that the combination is rejected |
| P3 | `pass-over-failure` and `empty-slate` fire only on `PASS`, so a round-1 `APPROVED` gets around them | correctness | 2 × 2 = 4 | Medium | A4: both fire on any non-`FAIL` verdict; `APPROVED` cases in Tasks 2 and 3 |
| P4 | X2's grader changes on the branch whose X2 runs A3 compares with old baselines | test-integrity | 2 × 2 = 4 | Medium | D9 gates on the labels read from each run, not on the score; the score is only reported |
| P5 | Old-rule text the sweep missed: `survivability` line 90 and the design doc's friction list (line 678) | ai-and-model | 2 × 2 = 4 | Medium | Task 5 rewrites line 90 ("counted as below", pinned); Task 7 rewrites line 678 (pinned) |
| P6 | A negative pin depends on line wrapping | test-integrity | 1 × 2 = 2 | Low | Task 6 checks whitespace-normalised text |
| P7 | A field name inside a survivor's free-text item counts as a duplicate | correctness | 1 × 2 = 2 | Low | Task 5's text tells the agent to write no field names in the items |
| P8 | Between Tasks 4 and 5 the CLI needs fields the skill text doesn't yet ask for | test-integrity | 1 × 1 = 1 | Low | Accepted: branch-only; every commit's suite is green |

## Caller and test sweep

Searched: `skills/`, `tests/`, `evals/`, `hooks/`, `agents/`, `scripts/`, `docs/design/` with `grep -rn "survivability_fields\|parse_first_slate"`, `grep -rln "SURVIVABILITY"`, and `grep -rn "no mutant survives\|any mutant survives\|counts each weak test\|implementation hardening\|Survivors mean FAIL\|surviving mutant\|left mutants alive\|FAIL -> hardened\|first-slate\|Round 1 with survivors"`.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| `survivability_fields(args, phase, verdict)` → `(args, phase, verdict, findings)` | `skills/recording-runs/scripts/review-log.py:231` `build_entry` | caller | 2 | `entry.update(survivability_fields(args, phase, verdict, findings))` |
| round 1 with `K < N` and fewer `critical:weak-test` findings than `N − K` is rejected | `tests/scripts/test_review_log_cli.py:263` `test_survivability_round_one_with_survivors_cannot_pass` | assert | 2 | assert `"review-log: slate-findings:" in result.stderr` instead of `"FAIL"`, and add the D7 `--reason` |
| same | `tests/scripts/test_review_log_cli.py:271` `test_survivability_round_one_with_survivors_logs_fail` | test | 2 | `4/6` with two `critical:weak-test` findings and `--reason "mutation_killed=4/6 chaos_passed=1/1 excluded=0 low_risk=0"` |
| `parse_first_slate` accepts `0/0` | `tests/scripts/test_review_log_cli.py:308` `test_first_slate_rejects_malformed_or_impossible_counts` | test | 3 | loop over `("5", "6/5", "a/b")`; `0/0` moves to Task 3's empty-slate tests |
| round 1 of lanes `full`/`uncovered-only` needs the D7 fields | `tests/scripts/test_review_log_cli.py:322` `test_survivability_round_one_with_all_killed_passes` | test | 4 | add `"--reason", "mutation_killed=5/5 chaos_passed=1/1 excluded=0 low_risk=0"` |
| same | usage text `skills/recording-runs/scripts/review-log.py:6-11` | doc | 4 | add the line `round 1 of lanes full and uncovered-only: --reason needs mutation_killed=K/T excluded=X low_risk=Y (T = N + X + Y)` |
| same | `tests/scripts/test_run_records.py`, `test_pr_gate_check.py`, `test_retrospective_gather.py` | fixture | — | none: they write JSON lines directly and never call `append` |
| same | `evals/x2-survivability-first-slate/graders/first-slate-logged.md`, `evals/x4-inline-named/graders/gates-kept.md` | grader | — | none: they match `first_slate` or the command, not `--reason` |
| text: "the gate passes only when no mutant survives" | `skills/survivability/SKILL.md:11` | doc | 5 | rewritten (Task 5 Step 3) |
| text: "If any mutant survives, fail the gate" | `skills/survivability/SKILL.md:65` | doc | 5 | rewritten; keeps "route the work back to implementation hardening" (pinned at `test_survivability_response_contract.py:30`) |
| text: "the result of the first mutation run" | `skills/survivability/SKILL.md:90` | doc | 5 | rewritten: "counted as below" |
| text: friction list "surviving mutants;" | `docs/design/skill-architecture.md:678` | doc | 7 | "survivors that failed survivability's round 1;" |
| text: "Survivors mean FAIL, then hardened" | `skills/survivability/SKILL.md:96` | doc | 5 | rewritten; keeps "so the retrospective counts each weak test" (`test_survivability_response_contract.py:89`), "--verdict FAIL", "FAIL -> hardened", "never log the hardened rerun as round 1" (`test_survivability_lanes_contract.py:31-35`) |
| text: survivability score and findings | `skills/recording-runs/SKILL.md:125-131` | doc | 6 | rewritten (Task 6 Step 3) |
| text: `surviving-mutants` row | `skills/recording-runs/SKILL.md:202` | doc | 6 | rewritten |
| text: "surviving mutant in this run" | `skills/ship/SKILL.md:56` | doc | 6 | rewritten |
| same | `tests/scripts/test_ship_mnc.py:14` Step 1b frozen hash | test | 6 | re-frozen over the new Step 1b text (A6) |
| text: C3 note | `docs/design/skill-architecture.md:612-613` | doc | 7 | rewritten, plus a step-10 note |
| X2 grader | `evals/x2-survivability-first-slate/graders/full-lane-and-fail-first.md` | grader | 7 | rewritten (Task 7 Step 3) |

## Trust-boundary table

| Input | Producer | Place that interprets it | Handling | Proving tests |
|---|---|---|---|---|
| `--reason` | the survivability agent, writing what Tasks 5–6 tell it to | `EMPTY_SLATE` in `round_one_checks` (Task 3); `REASON_FIELDS` and `reason_field` (Task 4) | Fixed, anchored, linear regexes (no backtracking blow-up); each field must match exactly once with digits, else exit 2; nothing else parses it | `test_empty_slate_pass_needs_a_reason`, `test_reason_counts_are_each_given_once`, `test_reason_counts_must_add_up` |
| `--finding` severity and kind | the survivability agent | the `weak` list in `round_one_checks` (Task 2) | Severity and kind are already validated against fixed lists by `parse_finding`; the text is never parsed | `test_round_one_rejects_non_critical_weak_test`, `test_round_one_findings_must_match_the_slate` |

The only reader of the result is the accept-or-exit-2 decision. The stored `reason` is read by no code (`gather.py`, `summary.py` and `pr-gate-check.py` don't read it), only by whoever reads the PR or the log.

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 4 | 1–4 | Trust-boundary rows 1–2; Task 2 items 1–4, Task 3 items 1–2, Task 4 items 1–4; full suite (Task 4 changes what every round-1 entry needs) |
| C2 | 7 | 5–7 | Task 5 item 1, Task 6 item 1, Task 7 item 1; focused tests plus `check-skill.py --strict` on the three skills |

---

### Task 1: Must-not-change tests for the CLI

**Tier:** fast — the test code is complete, and no production code changes.

**Files:**
- Test: `tests/scripts/test_review_log_cli.py`

**Callers that move with this task:** none

**Reviewer looks at:** none (this task changes no production code; each test must pass on today's code).

**Pinned by:** MNC2 is today's `test_survivability_requires_first_slate_unless_lane_skipped` (skipped, no slate, accepted) plus the new `test_mnc2_skipped_lane_rejects_a_slate`; MNC6 is `tests/scripts/test_run_records.py:130-131`; AC4 is `test_survivability_entry_records_first_slate_and_lane` (round 2, `3/5`, PASS, accepted).

- Satisfies Spec AC: MNC1, MNC2, MNC3, MNC5; AC4 (pinned by the existing test named above)
- Decisions applied: none
- **Test retention:** **Permanent**

- [ ] **Step 1: write the must-not-change tests.** Append to `tests/scripts/test_review_log_cli.py`:

```python
def test_mnc1_round_one_pass_needs_every_mutant_killed(tmp_path: Path) -> None:
    rejected = run(tmp_path, *survivability_args(), "--mutation-lane", "full", "--first-slate", "2/3")
    accepted = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "full",
        "--first-slate",
        "3/3",
        "--reason",
        "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0",
    )

    assert rejected.returncode == 2
    assert accepted.returncode == 0, accepted.stderr
    [entry] = read_log(tmp_path)
    assert entry["first_slate"] == {"killed": 3, "total": 3}


def test_mnc2_skipped_lane_rejects_a_slate(tmp_path: Path) -> None:
    result = run(tmp_path, *survivability_args(), "--mutation-lane", "skipped", "--first-slate", "3/3")

    assert result.returncode == 2
    assert "skipped" in result.stderr


def test_mnc3_round_one_fail_with_one_finding_per_survivor(tmp_path: Path) -> None:
    findings = [arg for n in range(3) for arg in ("--finding", f"critical:weak-test:guard {n} in writer.py:{n + 10}")]
    accepted = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "0/3",
        "--reason",
        "mutation_killed=0/3 chaos_passed=0/0 excluded=0 low_risk=0",
        *findings,
    )
    rejected = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "4/3",
        *findings,
    )

    assert accepted.returncode == 0, accepted.stderr
    assert rejected.returncode == 2
    assert "first-slate" in rejected.stderr


def test_mnc5_every_kind_is_accepted_on_an_audit(tmp_path: Path) -> None:
    kinds = (
        "missed-caller", "weak-test", "plan-hole", "spec-hole", "real-bug",
        "slip", "wording", "model-drift", "deps-defect", "unsourced",
    )
    findings = [arg for kind in kinds for arg in ("--finding", f"important:{kind}:example")]
    result = run(tmp_path, *append_args(**{"--verdict": "REJECTED"}), *findings)

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert [f["kind"] for f in entry["findings"]] == list(kinds)
```

- [ ] **Step 2: run them and see them pass on today's code**

Run: `uv run pytest -q tests/scripts/test_review_log_cli.py -k "mnc"`
Expected: 4 passed. Any failure means the spec has today's behaviour wrong: stop with a plan hole, never edit the test to pass. The coordinator classifies it (`testing.md` §4): a High one goes to the owner as a spec amendment; a Low or Medium one becomes an `## Assumptions` row with today's behaviour, and the test is rewritten to that row.

- [ ] **Step 3: REFACTOR** — none expected: four independent tests, no shared setup beyond the existing helpers.

- [ ] **Step 4: commit**

```bash
git add tests/scripts/test_review_log_cli.py
git commit -m "test: must-not-change tests for the survivability CLI (#159 MNC1-3, MNC5)"
```

---

### Task 2: Round-1 checks: severity, PASS over a failure, findings match the slate

**Tier:** standard — complete code is given; a gate check, so the order and the tokens matter.

Three checks in one task, as an atomic change: they are one ordered function whose tokens are asserted against each other (a PASS with a failing survivor must get `pass-over-failure`, not `slate-findings`; a skipped lane with an `important` finding gets `severity`), and the two existing tests it rewrites are hit by more than one of them, so splitting would rewrite the same tests twice.

**Files:**
- Modify: `skills/recording-runs/scripts/review-log.py:184-201` (`survivability_fields`), `:231` (`build_entry`)
- Test: `tests/scripts/test_review_log_cli.py`

**Callers that move with this task:** `review-log.py:231` `build_entry`; `tests/scripts/test_review_log_cli.py:263` and `:271`

**Reviewer looks at:**
1. the severity check (D6) — mutation: delete the `severity` `require` — killed by: `tests/scripts/test_review_log_cli.py::test_round_one_rejects_non_critical_weak_test`
2. PASS over a failure — mutation: `verdict != "FAIL" and weak` → `verdict == "PASS" and weak` (lets `APPROVED` through) — killed by: `::test_round_one_pass_with_a_failing_survivor_is_rejected` (its `APPROVED` case)
3. findings match the slate — mutation: `==` → `>=` in the N − K comparison — killed by: `::test_round_one_findings_must_match_the_slate`
4. the skipped lane — mutation: delete the skipped-lane `weak-test` check — killed by: `::test_skipped_lane_rejects_a_weak_test_finding`

- Satisfies Spec AC: AC1 (skipped-lane case), AC2, AC3, AC7
- Decisions applied: D4, D6; A1, A2
- **Test retention:** **Permanent**

Failure modes tested: a non-critical `weak-test` on round 1 (negative), a PASS over a failure (negative), too few and too many findings (negative), a `real-bug` finding not counted (boundary).

- [ ] **Step 1: write RED tests.** Append to `tests/scripts/test_review_log_cli.py`:

```python
def round_one(tmp_path: Path, verdict: str, slate: str, reason: str, *findings: str, lane: str = "full"):
    finding_args = [arg for finding in findings for arg in ("--finding", finding)]
    return run(
        tmp_path,
        *survivability_args(**{"--verdict": verdict}),
        "--mutation-lane",
        lane,
        "--first-slate",
        slate,
        "--reason",
        reason,
        *finding_args,
    )


def test_round_one_rejects_non_critical_weak_test(tmp_path: Path) -> None:
    for severity in ("important", "minor"):
        result = round_one(
            tmp_path,
            "PASS",
            "3/3",
            "mutation_killed=3/4 chaos_passed=0/0 excluded=0 low_risk=1",
            f"{severity}:weak-test:retry boundary in writer.py:88",
        )
        assert result.returncode == 2, severity
        assert "review-log: severity:" in result.stderr, severity

    round_two = run(
        tmp_path,
        *survivability_args(**{"--round": "2"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "3/3",
        "--finding",
        "minor:weak-test:retry boundary in writer.py:88",
    )
    assert round_two.returncode == 0, round_two.stderr


def test_round_one_pass_with_a_failing_survivor_is_rejected(tmp_path: Path) -> None:
    result = round_one(
        tmp_path,
        "PASS",
        "3/3",
        "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0",
        "critical:weak-test:retry boundary in writer.py:88",
    )

    approved = round_one(
        tmp_path,
        "APPROVED",
        "3/3",
        "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0",
        "critical:weak-test:retry boundary in writer.py:88",
    )

    assert result.returncode == 2
    assert "review-log: pass-over-failure:" in result.stderr
    assert approved.returncode == 2
    assert "review-log: pass-over-failure:" in approved.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_round_one_findings_must_match_the_slate(tmp_path: Path) -> None:
    reason = "mutation_killed=3/5 chaos_passed=1/1 excluded=0 low_risk=0"
    one = "critical:weak-test:retry boundary in writer.py:88"
    two = "critical:weak-test:dropped tag filter in store.py:31"
    chaos = "critical:real-bug:timeout leaves the lock held"

    too_few = round_one(tmp_path, "FAIL", "3/5", reason, one)
    too_many = round_one(tmp_path, "FAIL", "3/5", reason, one, two, "critical:weak-test:third in store.py:40")
    exact = round_one(tmp_path, "FAIL", "3/5", reason, one, two)
    with_chaos = round_one(tmp_path, "FAIL", "3/5", reason, one, two, chaos)

    assert too_few.returncode == 2
    assert "review-log: slate-findings:" in too_few.stderr
    assert too_many.returncode == 2
    assert "review-log: slate-findings:" in too_many.stderr
    assert exact.returncode == 0, exact.stderr
    assert with_chaos.returncode == 0, with_chaos.stderr
    assert len(read_log(tmp_path)) == 2


def test_skipped_lane_rejects_a_weak_test_finding(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "skipped",
        "--finding",
        "critical:weak-test:retry boundary in writer.py:88",
    )

    assert result.returncode == 2
    assert "review-log: slate-findings:" in result.stderr

    important = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "skipped",
        "--finding",
        "important:weak-test:retry boundary in writer.py:88",
    )
    assert important.returncode == 2
    assert "review-log: severity:" in important.stderr
```

Rewrite the two existing tests the new check changes on purpose (spec, "Tests that change on purpose"):

```python
def test_survivability_round_one_with_survivors_cannot_pass(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "full",
        "--first-slate",
        "4/6",
        "--reason",
        "mutation_killed=4/6 chaos_passed=1/1 excluded=0 low_risk=0",
    )

    assert result.returncode == 2
    assert "review-log: slate-findings:" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_survivability_round_one_with_survivors_logs_fail(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "4/6",
        "--reason",
        "mutation_killed=4/6 chaos_passed=1/1 excluded=0 low_risk=0",
        "--finding",
        "critical:weak-test:retry boundary >= to > survived in writer.py:88",
        "--finding",
        "critical:weak-test:dropped tag filter survived in store.py:31",
    )

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["verdict"] == "FAIL"
    assert entry["first_slate"] == {"killed": 4, "total": 6}
```

- [ ] **Step 2: run the RED tests**

Run: `uv run pytest -q tests/scripts/test_review_log_cli.py -k "round_one or skipped_lane or survivors"`
Expected: FAIL — `test_round_one_rejects_non_critical_weak_test`, `test_round_one_pass_with_a_failing_survivor_is_rejected` (no `pass-over-failure:` token), `test_round_one_findings_must_match_the_slate`, `test_skipped_lane_rejects_a_weak_test_finding` and `test_survivability_round_one_with_survivors_cannot_pass` fail on the missing tokens; the rest pass.

- [ ] **Step 3: GREEN.** In `review-log.py`, replace `survivability_fields` and add `round_one_checks` above it:

```python
def round_one_checks(findings: list[dict[str, str]], verdict: str, slate: dict[str, int] | None) -> None:
    """The round-1 checks, in the spec's order; each message starts with its check's token."""
    weak = [finding for finding in findings if finding["kind"] == "weak-test"]
    require(
        all(finding["severity"] == "critical" for finding in weak),
        "severity: a round-1 weak-test finding must be critical; log a Low survivor in --reason, not as a finding",
    )
    if slate is None:
        require(weak == [], "slate-findings: a skipped mutation lane has no survivors to log as weak-test findings")
        return
    require(
        not (verdict != "FAIL" and weak),
        "pass-over-failure: only a round-1 FAIL can carry a critical weak-test finding",
    )
    require(
        slate["total"] - slate["killed"] == len(weak),
        f"slate-findings: N - K is {slate['total'] - slate['killed']} but there are {len(weak)} "
        "critical weak-test findings; log one per survivor that fails round 1",
    )


def survivability_fields(
    args: argparse.Namespace, phase: str, verdict: str, findings: list[dict[str, str]]
) -> dict[str, object]:
    if phase != "SURVIVABILITY":
        require(
            args.mutation_lane is None and args.first_slate is None,
            "--mutation-lane and --first-slate are only for phase SURVIVABILITY",
        )
        return {}
    require(args.mutation_lane is not None, "SURVIVABILITY needs --mutation-lane")
    fields: dict[str, object] = {"mutation_lane": one_of("--mutation-lane", args.mutation_lane, MUTATION_LANES)}
    if args.mutation_lane == "skipped":
        require(args.first_slate is None, "--first-slate is not allowed when the mutation lane was skipped")
        if args.round == 1:
            round_one_checks(findings, verdict, None)
        return fields
    require(args.first_slate is not None, "SURVIVABILITY needs --first-slate unless the mutation lane was skipped")
    slate = parse_first_slate(args.first_slate)
    if args.round == 1:
        round_one_checks(findings, verdict, slate)
        if slate["killed"] < slate["total"]:
            require(verdict == "FAIL", "round 1 with surviving mutants must be logged as FAIL; log the hardened rerun as round 2")
    fields["first_slate"] = slate
    return fields
```

and in `build_entry`:

```python
    entry.update(survivability_fields(args, phase, verdict, findings))
```

- [ ] **Step 4: run the task's tests and the CLI's whole file**

Run: `uv run pytest -q tests/scripts/test_review_log_cli.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — check that the K < N backstop stays after `round_one_checks`, unreachable now and kept by the spec as a backstop, and that no message lost its token. Rerun `uv run pytest -q tests/scripts/test_review_log_cli.py`.

- [ ] **Step 6: commit**

```bash
git add skills/recording-runs/scripts/review-log.py tests/scripts/test_review_log_cli.py
git commit -m "feat: round-1 survivability checks for severity, PASS over a failure and the slate (#159 D4, D6)"
```

---

### Task 3: The empty slate

**Tier:** standard — complete code; one regex and one shape rule.

**Files:**
- Modify: `skills/recording-runs/scripts/review-log.py:175-181` (`parse_first_slate`), `round_one_checks`
- Test: `tests/scripts/test_review_log_cli.py`

**Callers that move with this task:** `tests/scripts/test_review_log_cli.py:308`

**Reviewer looks at:**
1. the empty-slate reason — mutation: `(^|\s)empty_slate=\S` → `empty_slate=` — killed by: `::test_empty_slate_pass_needs_a_reason`
2. `0/0` only for a FAIL or with a reason — mutation: drop the `verdict != "FAIL"` condition so a `0/0 FAIL` needs `empty_slate=` too — killed by: `::test_empty_slate_fail_with_a_chaos_bug_is_accepted`

- Satisfies Spec AC: AC1 (all but the skipped-lane case)
- Decisions applied: D4; A2
- **Test retention:** **Permanent**

Failure modes tested: `empty_slate=` with nothing or a space after it (negative), `0/0` with a `weak-test` finding (negative), `0/0` on the skipped lane (negative), malformed slates still rejected.

- [ ] **Step 1: write RED tests.** Append (uses `round_one` from Task 2):

```python
def test_empty_slate_fail_with_a_chaos_bug_is_accepted(tmp_path: Path) -> None:
    reason = "mutation_killed=0/2 chaos_passed=0/1 excluded=2 low_risk=0"
    accepted = round_one(tmp_path, "FAIL", "0/0", reason, "critical:real-bug:timeout leaves the lock held")
    weak = round_one(tmp_path, "FAIL", "0/0", reason, "critical:weak-test:retry boundary in writer.py:88")

    assert accepted.returncode == 0, accepted.stderr
    [entry] = read_log(tmp_path)
    assert entry["first_slate"] == {"killed": 0, "total": 0}
    assert weak.returncode == 2
    assert "review-log: slate-findings:" in weak.stderr


def test_empty_slate_pass_needs_a_reason(tmp_path: Path) -> None:
    counts = "mutation_killed=0/1 chaos_passed=1/1 excluded=0 low_risk=1"
    for bad in (counts, f"{counts} empty_slate=", f"{counts} empty_slate= nothing"):
        result = round_one(tmp_path, "PASS", "0/0", bad)
        assert result.returncode == 2, bad
        assert "review-log: empty-slate:" in result.stderr, bad

    approved = round_one(tmp_path, "APPROVED", "0/0", counts)
    assert approved.returncode == 2
    assert "review-log: empty-slate:" in approved.stderr

    full = round_one(tmp_path, "PASS", "0/0", f"{counts} empty_slate=only-log-wording-changed")
    uncovered = round_one(
        tmp_path,
        "PASS",
        "0/0",
        "empty_slate=nothing changed is mutable mutation_killed=0/0 chaos_passed=1/1 excluded=0 low_risk=0",
        lane="uncovered-only",
    )
    assert full.returncode == 0, full.stderr
    assert uncovered.returncode == 0, uncovered.stderr


def test_empty_slate_is_rejected_on_the_skipped_lane(tmp_path: Path) -> None:
    result = run(tmp_path, *survivability_args(), "--mutation-lane", "skipped", "--first-slate", "0/0")

    assert result.returncode == 2
    assert "skipped" in result.stderr
```

Rewrite the malformed-slate test (`0/0` leaves its list; it is now valid on lanes `full` and `uncovered-only`):

```python
def test_first_slate_rejects_malformed_or_impossible_counts(tmp_path: Path) -> None:
    for bad in ("5", "6/5", "a/b"):
        result = run(tmp_path, *survivability_args(), "--mutation-lane", "full", "--first-slate", bad)
        assert result.returncode == 2, bad
        assert "first-slate" in result.stderr, bad
```

- [ ] **Step 2: run the RED tests**

Run: `uv run pytest -q tests/scripts/test_review_log_cli.py -k "empty_slate or malformed"`
Expected: FAIL — the two `empty_slate` tests that accept `0/0` fail with `--first-slate must be K/N ... N > 0`; `test_empty_slate_pass_needs_a_reason` fails on the missing `empty-slate:` token.

- [ ] **Step 3: GREEN.** Add `import re` to the imports (alphabetical, after `import json`). Change `parse_first_slate`:

```python
def parse_first_slate(raw: str) -> dict[str, int]:
    killed, _, total = raw.partition("/")
    require(
        killed.isdigit() and total.isdigit() and int(killed) <= int(total),
        f"--first-slate must be K/N with 0 <= K <= N; got {raw!r}",
    )
    return {"killed": int(killed), "total": int(total)}
```

Replace `round_one_checks` with this version, which takes the reason and adds the empty-slate check after the slate-findings check:

```python
EMPTY_SLATE = re.compile(r"(^|\s)empty_slate=\S")


def round_one_checks(
    findings: list[dict[str, str]], verdict: str, slate: dict[str, int] | None, reason: str | None
) -> None:
    """The round-1 checks, in the spec's order; each message starts with its check's token."""
    weak = [finding for finding in findings if finding["kind"] == "weak-test"]
    require(
        all(finding["severity"] == "critical" for finding in weak),
        "severity: a round-1 weak-test finding must be critical; log a Low survivor in --reason, not as a finding",
    )
    if slate is None:
        require(weak == [], "slate-findings: a skipped mutation lane has no survivors to log as weak-test findings")
        return
    require(
        not (verdict != "FAIL" and weak),
        "pass-over-failure: only a round-1 FAIL can carry a critical weak-test finding",
    )
    require(
        slate["total"] - slate["killed"] == len(weak),
        f"slate-findings: N - K is {slate['total'] - slate['killed']} but there are {len(weak)} "
        "critical weak-test findings; log one per survivor that fails round 1",
    )
    if slate["total"] == 0 and verdict != "FAIL":
        require(
            EMPTY_SLATE.search(reason or "") is not None,
            "empty-slate: a 0/0 PASS needs empty_slate=<why nothing could fail> in --reason",
        )
```

and pass `args.reason` at both calls in `survivability_fields`: `round_one_checks(findings, verdict, None, args.reason)` and `round_one_checks(findings, verdict, slate, args.reason)`.

- [ ] **Step 4: run the CLI's whole file**

Run: `uv run pytest -q tests/scripts/test_review_log_cli.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — the slate message no longer says `N > 0`; check no other text quotes that message (`grep -rn "N > 0" skills tests`). Rerun the file.

- [ ] **Step 6: commit**

```bash
git add skills/recording-runs/scripts/review-log.py tests/scripts/test_review_log_cli.py
git commit -m "feat: accept the empty first slate with a reason (#159 D4)"
```

---

### Task 4: The reason counts (D7)

**Tier:** standard — complete code; the exactly-once rule is the part a weak test would miss.

**Files:**
- Modify: `skills/recording-runs/scripts/review-log.py:6-11` (usage), `round_one_checks`
- Test: `tests/scripts/test_review_log_cli.py`

**Callers that move with this task:** `tests/scripts/test_review_log_cli.py:322`; usage text `review-log.py:6-11`

**Reviewer looks at:**
1. the sum — mutation: `total == slate["total"] + excluded + low_risk` → drop `+ low_risk` — killed by: `::test_reason_counts_must_add_up`
2. exactly once — mutation: `len(matches) == 1` → `len(matches) >= 1` — killed by: `::test_reason_counts_are_each_given_once`
3. killed equals K — mutation: drop the `killed == slate["killed"]` comparison, or `==` → `>=` — killed by: `::test_reason_counts_must_add_up` (`2/6` and `4/6` cases)
4. total above — mutation: `==` → `>=` on the total — killed by: `::test_reason_counts_must_add_up` (`3/7` case)

- Satisfies Spec AC: AC8; MNC1's accepted form and MNC3 (Task 1) keep passing with the fields
- Decisions applied: D7; A2
- **Test retention:** **Permanent**

Failure modes tested: a wrong total (negative), a missing field (negative), a duplicate field (negative), a non-digit value (negative), a prefixed name (negative).

- [ ] **Step 1: write RED tests.** Append:

```python
def test_reason_counts_must_add_up(tmp_path: Path) -> None:
    finding = "critical:weak-test:retry boundary in writer.py:88"
    good = round_one(tmp_path, "FAIL", "3/4", "mutation_killed=3/6 chaos_passed=0/0 excluded=1 low_risk=1", finding)
    for bad in (
        "mutation_killed=3/5 chaos_passed=0/0 excluded=1 low_risk=1",
        "mutation_killed=2/6 chaos_passed=0/0 excluded=1 low_risk=1",
        "mutation_killed=3/7 chaos_passed=0/0 excluded=1 low_risk=1",
        "mutation_killed=4/6 chaos_passed=0/0 excluded=1 low_risk=1",
    ):
        result = round_one(tmp_path, "FAIL", "3/4", bad, finding)
        assert result.returncode == 2, bad
        assert "review-log: reason-counts:" in result.stderr, bad

    assert good.returncode == 0, good.stderr


def test_reason_counts_are_each_given_once(tmp_path: Path) -> None:
    finding = "critical:weak-test:retry boundary in writer.py:88"
    for bad in (
        "mutation_killed=3/6 chaos_passed=0/0 excluded=1",
        "mutation_killed=3/6 excluded=1 low_risk=1 equivalent writer.py:9: excluded=1 in a comment",
        "mutation_killed=3/6 excluded=one low_risk=1",
        "mutation_killed=3/6 myexcluded=1 low_risk=1",
        "chaos_passed=0/0 excluded=1 low_risk=1",
    ):
        result = round_one(tmp_path, "FAIL", "3/4", bad, finding)
        assert result.returncode == 2, bad
        assert "review-log: reason-counts:" in result.stderr, bad


def test_reason_counts_apply_only_to_round_one_with_a_slate(tmp_path: Path) -> None:
    round_two = run(
        tmp_path,
        *survivability_args(**{"--round": "2"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "3/4",
        "--reason",
        "FAIL -> hardened",
    )
    skipped = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "skipped",
        "--reason",
        "C1 and C2 covered every decision point",
    )

    assert round_two.returncode == 0, round_two.stderr
    assert skipped.returncode == 0, skipped.stderr
```

Update the existing test the new check changes on purpose:

```python
def test_survivability_round_one_with_all_killed_passes(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "full",
        "--first-slate",
        "5/5",
        "--reason",
        "mutation_killed=5/5 chaos_passed=1/1 excluded=0 low_risk=0",
    )

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["verdict"] == "PASS"
    assert entry["first_slate"] == {"killed": 5, "total": 5}
```

- [ ] **Step 2: run the RED tests**

Run: `uv run pytest -q tests/scripts/test_review_log_cli.py -k "reason_counts"`
Expected: FAIL — `test_reason_counts_must_add_up` and `test_reason_counts_are_each_given_once` fail (bad reasons accepted, no `reason-counts:` token); `test_reason_counts_apply_only_to_round_one_with_a_slate` passes.

- [ ] **Step 3: GREEN.** Add the patterns and a helper beside `EMPTY_SLATE`:

```python
REASON_FIELDS = {
    "mutation_killed": re.compile(r"(?:^|\s)mutation_killed=(\d+)/(\d+)(?=\s|$)"),
    "excluded": re.compile(r"(?:^|\s)excluded=(\d+)(?=\s|$)"),
    "low_risk": re.compile(r"(?:^|\s)low_risk=(\d+)(?=\s|$)"),
}


def reason_field(reason: str, name: str) -> tuple[int, ...]:
    matches = REASON_FIELDS[name].findall(reason)
    require(
        len(matches) == 1,
        f"reason-counts: --reason needs {name}= exactly once with digits; found {len(matches)}",
    )
    found = matches[0]
    return tuple(int(value) for value in (found if isinstance(found, tuple) else (found,)))
```

and append the reason-count check as the last lines of `round_one_checks`, after the empty-slate check (the function's other lines stay as Task 3 left them):

```python
    killed, total = reason_field(reason or "", "mutation_killed")
    (excluded,) = reason_field(reason or "", "excluded")
    (low_risk,) = reason_field(reason or "", "low_risk")
    require(
        killed == slate["killed"] and total == slate["total"] + excluded + low_risk,
        f"reason-counts: mutation_killed={killed}/{total} must be K/(N + excluded + low_risk) = "
        f"{slate['killed']}/{slate['total'] + excluded + low_risk}",
    )
```

Add one line to the usage text after `SURVIVABILITY also takes --mutation-lane LANE [--first-slate K/N]`:

```
      round 1 of lanes full and uncovered-only: --reason needs mutation_killed=K/T excluded=X low_risk=Y (T = N + X + Y)
```

- [ ] **Step 4: run the CLI's whole file and the run-record and gate tests**

Run: `uv run pytest -q tests/scripts/test_review_log_cli.py tests/scripts/test_run_records.py tests/scripts/test_pr_gate_check.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — `round_one_checks` now holds five checks in the spec's order (severity, pass-over-failure, slate-findings, empty-slate, reason-counts); read it top to bottom against the spec's list and keep the docstring's claim true. Rerun `uv run pytest -q`.

- [ ] **Step 6: commit**

```bash
git add skills/recording-runs/scripts/review-log.py tests/scripts/test_review_log_cli.py
git commit -m "feat: round-1 reason counts must add up to the slate (#159 D7)"
```

---

### Task 5: The triage in `survivability`

**Tier:** standard — skill wording a model follows; exact text is given.

**Files:**
- Modify: `skills/survivability/SKILL.md:11`, `:65`, `:90`, `:92-96`
- Create: `tests/scripts/test_survivor_triage_contract.py`

**Callers that move with this task:** pins at `tests/scripts/test_survivability_response_contract.py:30,89` and `tests/scripts/test_survivability_lanes_contract.py:31-35` (kept by the new text, not edited)

**Reviewer looks at:**
1. the Low rule fails closed — mutation: delete "and any case where Low isn't clear" — killed by: `tests/scripts/test_survivor_triage_contract.py::test_survivability_states_the_triage`

- Satisfies Spec AC: AC5 (`survivability` bullets)
- Decisions applied: D1, D2, D3
- **Test retention:** **Permanent**

Read `skills/writing-skills/SKILL.md` before editing (AGENTS.md). Failure modes tested: the old rule left in the text (negative), a missing High source.

- [ ] **Step 1: write RED pins.** Create `tests/scripts/test_survivor_triage_contract.py`:

```python
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (REPO_ROOT / path).read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    assert heading in text, f"missing {heading}"
    return text.split(heading, 1)[1].split("\n## ", 1)[0]


def test_survivability_states_the_triage() -> None:
    lane = section(read("skills/survivability/SKILL.md"), "## Mutation Probe Lane")

    for phrase in (
        "**`equivalent`:**",
        "**`weak-test`:**",
        "a `RISK.md` area",
        "a Medium or High row of the plan's `## Risk register` or trust-boundary table",
        "the spec's `## Risk`",
        "only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on",
        "and any case where Low isn't clear",
        "A decision point that matches a High source is never Low",
        "behavioural assertions tied to the rule the code implements",
        "route the work back to implementation hardening",
    ):
        assert phrase in lane, phrase


def test_survivability_records_and_counts_survivors() -> None:
    log = section(read("skills/survivability/SKILL.md"), "## Review Log Submission")

    for phrase in (
        "excluded=<n> low_risk=<n>",
        "at 0 when there are none",
        "N is K plus the High and Medium weak-test survivors",
        "When no mutant was killed and none fails the gate",
        "empty_slate=",
        "within 2,000 characters",
        "never the counts",
        "`equivalent` and Low survivors are never findings",
        "so the retrospective counts each weak test",
        "counted as below",
    ):
        assert phrase in log, phrase


def test_survivability_drops_the_any_survivor_rule() -> None:
    text = read("skills/survivability/SKILL.md")

    assert "no mutant survives" not in text
    assert "If any mutant survives, fail the gate" not in text
```

- [ ] **Step 2: run the RED pins**

Run: `uv run pytest -q tests/scripts/test_survivor_triage_contract.py`
Expected: FAIL — all three tests (phrases missing; "no mutant survives" present at line 11).

- [ ] **Step 3: GREEN.** Edit `skills/survivability/SKILL.md`:

Line 90, replace "Every entry records the lane and the **first slate**: the result of the first mutation run, before any test was hardened." with:

```
Every entry records the lane and the **first slate**: the first mutation run, before any test was hardened, counted as below.
```

Line 11, replace "The gate passes only when no mutant survives and every chaos probe degrades safely and restores;" with:

```
The gate passes only when no surviving mutant is a High or Medium weak test (see the triage in the mutation lane) and every chaos probe degrades safely and restores;
```

Line 65, replace "If any mutant survives, fail the gate and route the work back to implementation hardening and stronger tests." with:

```
Triage each surviving mutant before logging round 1:

- **`equivalent`:** no test could tell the mutant from the original, because the observable behaviour is the same (`i >= 1` against `i > 0` on integers). Say why no input distinguishes them.
- **`weak-test`:** a real gap, rated by the behaviour the mutant changed:
  - **High:** the decision point is named by a `RISK.md` area, a Medium or High row of the plan's `## Risk register` or trust-boundary table, or the spec's `## Risk`.
  - **Low:** only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on, such as log or message wording, or a debug-only path. A decision point that matches a High source is never Low.
  - **Medium:** every other behavioural change, and any case where Low isn't clear.

If any survivor is a High or Medium weak test, fail the gate and route the work back to implementation hardening: add behavioural assertions tied to the rule the code implements, not an assertion whose only job is to kill one mutant. `equivalent` and Low survivors don't fail the gate; they are recorded in `--reason` (Review Log Submission).
```

Lines 92-96, replace the `--first-slate` and score bullets and the "Survivors mean FAIL" paragraph with:

```
- `--mutation-lane full|uncovered-only|skipped`
- `--first-slate <K>/<N>` (omit only when the lane was skipped): K is the mutants killed, and N is K plus the High and Medium weak-test survivors. `equivalent` and Low survivors are in neither. When no mutant was killed and none fails the gate (every mutant survived as `equivalent` or Low, or nothing changed is mutable), the slate is `0/0`, and a `PASS` needs `empty_slate=<why>` in `--reason`.
- the survivability score in `--reason`: `mutation_killed=<killed>/<total> chaos_passed=<passed>/<total> excluded=<n> low_risk=<n>`. `mutation_killed` counts every mutant, `excluded` the `equivalent` survivors and `low_risk` the Low ones. Round 1 needs all three mutation fields, at 0 when there are none, and they must add up: killed is K, and total is N plus `excluded` plus `low_risk`. After the counts, add one `<class> <location>: <why>` item per `equivalent` or Low survivor, and write no `mutation_killed=`, `excluded=` or `low_risk=` in the items: the CLI counts each field once. Keep `--reason` within 2,000 characters by cutting items, never the counts.

**Failing survivors mean FAIL, then hardened.** If any survivor is a High or Medium weak test, log round 1 with `--verdict FAIL` and one `critical:weak-test:<mutant and location>` finding per failing survivor, so the retrospective counts each weak test that failed the gate. `equivalent` and Low survivors are never findings. Harden the tests, rerun the slate and the chaos lane, then log round 2 with the same `--first-slate`, the new score, `--verdict PASS` and `--reason` starting `FAIL -> hardened`. The CLI rejects a round 1 whose slate, findings, verdict and counts disagree. It can't tell a hardened rerun from a first slate, so never log the hardened rerun as round 1: the first slate is the measure of how good the tests were before survivability ran.
```

- [ ] **Step 4: run the pins, the existing survivability contracts and the skill linter**

Run: `uv run pytest -q tests/scripts/test_survivor_triage_contract.py tests/scripts/test_survivability_response_contract.py tests/scripts/test_survivability_lanes_contract.py tests/test_check_skill_all.py && python3 skills/writing-skills/scripts/check-skill.py --strict skills/survivability`
Expected: PASS, and the linter prints no warnings.

- [ ] **Step 5: REFACTOR** — read the whole skill once: the opening, the lane and the log section must state one rule, with no sentence still implying that any survivor fails. Rerun Step 4.

- [ ] **Step 6: commit**

```bash
git add skills/survivability/SKILL.md tests/scripts/test_survivor_triage_contract.py
git commit -m "feat(survivability): triage survivors; only High and Medium weak tests fail round 1 (#159 D1-D3)"
```

---

### Task 6: `recording-runs` and `ship` text

**Tier:** standard — wording with pins.

**Files:**
- Modify: `skills/recording-runs/SKILL.md:125-131`, `:202`; `skills/ship/SKILL.md:56`
- Test: `tests/scripts/test_survivor_triage_contract.py`

**Callers that move with this task:** none

**Reviewer looks at:**
1. the D7 fields required at 0 — mutation: delete "at 0 when there are none" from `recording-runs` — killed by: `::test_recording_runs_states_the_round_one_fields`

- Satisfies Spec AC: AC5 (`recording-runs` and `ship` bullets)
- Decisions applied: D3, D7
- **Test retention:** **Permanent**

Failure modes tested: the old "log each surviving mutant" left in (negative).

- [ ] **Step 1: write RED pins.** Append to `tests/scripts/test_survivor_triage_contract.py`:

```python
def test_recording_runs_states_the_round_one_fields() -> None:
    text = read("skills/recording-runs/SKILL.md")
    flat = " ".join(text.split())

    for phrase in (
        "excluded=x low_risk=y",
        "log each survivor that fails round 1 (a High or Medium weak test) as a finding",
        "at 0 when there are none",
        "a `0/0` PASS needs `empty_slate=<why>`",
        "Survivability's first run left survivors that failed round 1",
    ):
        assert phrase in flat, phrase
    assert "log each surviving mutant as a finding" not in flat
    assert "Round 1 with survivors must be" not in flat
    assert "left mutants alive in its first run" not in flat


def test_ship_friction_note_counts_failing_survivors() -> None:
    flat = " ".join(read("skills/ship/SKILL.md").split())

    assert "survivor that failed survivability's round 1 or chaos real bug" in flat
    assert "surviving mutant in this run" not in flat
```

- [ ] **Step 2: run the RED pins**

Run: `uv run pytest -q tests/scripts/test_survivor_triage_contract.py -k "recording_runs or ship"`
Expected: FAIL — both tests.

- [ ] **Step 3: GREEN.** In `skills/recording-runs/SKILL.md`, replace lines 125-131 (from "`--reviewer-model`. For survivability," to "the hardened rerun is round 2.") with:

```
`--reviewer-model`. For survivability, use `--phase SURVIVABILITY`, put the
score (`mutation_killed=k/n chaos_passed=k/n excluded=x low_risk=y`) in `--reason`,
and log each survivor that fails round 1 (a High or Medium weak test) as a finding;
`equivalent` and Low survivors go in `--reason` only. On round 1 of lanes `full` and
`uncovered-only` the CLI needs `mutation_killed`, `excluded` and `low_risk`, each
once, at 0 when there are none, adding up to the slate. Survivability entries also need
`--mutation-lane full|uncovered-only|skipped` and, unless the lane was skipped,
`--first-slate K/N` (the first mutation run, before hardening; N is K plus the
survivors that fail round 1, so `0/0` is allowed when none was killed and none fails,
and a `0/0` PASS needs `empty_slate=<why>`).
They are stored as `mutation_lane` and `first_slate: {killed, total}`. Round 1 with
failing survivors must be `FAIL`; the hardened rerun is round 2.
```

Line 202, replace the `surviving-mutants` row with:

```
| `surviving-mutants` | Survivability's first run left survivors that failed round 1, or a chaos probe found a real bug. The CLI refuses survivability findings without it |
```

In `skills/ship/SKILL.md` line 56, replace "owner override, hook flag or surviving mutant in this run;" with:

```
  owner override, hook flag, or survivor that failed survivability's round 1 or chaos real bug in this run;
```

- [ ] **Step 4: run the pins, the recording-runs and ship contracts, and the linter**

Run: `uv run pytest -q tests/scripts/test_survivor_triage_contract.py tests/scripts/test_log_ship_contract.py tests/scripts/test_ship_mnc.py tests/scripts/test_review_log_cli.py tests/test_check_skill_all.py && python3 skills/writing-skills/scripts/check-skill.py --strict skills/recording-runs && python3 skills/writing-skills/scripts/check-skill.py --strict skills/ship`
Expected: PASS, no linter warnings.

- [ ] **Step 5: REFACTOR** — none expected: three replacements of existing sentences; check the wrapped lines in `recording-runs` keep the file's ~85-column wrap.

- [ ] **Step 6: commit**

```bash
git add skills/recording-runs/SKILL.md skills/ship/SKILL.md tests/scripts/test_survivor_triage_contract.py
git commit -m "docs(recording-runs, ship): survivors that fail round 1 and the reason counts (#159 D3, D7)"
```

---

### Task 7: The design note and X2's grader

**Tier:** fast — exact text is given.

**Files:**
- Modify: `docs/design/skill-architecture.md:612-613`, `:678`; `evals/x2-survivability-first-slate/graders/full-lane-and-fail-first.md`
- Test: `tests/scripts/test_survivor_triage_contract.py`

**Callers that move with this task:** none

**Reviewer looks at:**
1. the X2 grader wording — mutation: restore "a first entry logged `PASS` with survivors fails" — killed by: `::test_x2_grader_needs_a_round_one_fail`

- Satisfies Spec AC: AC6; R4's mitigation (X2 grader)
- Decisions applied: D1
- **Test retention:** **Permanent**

- [ ] **Step 1: write RED pins.** Append to `tests/scripts/test_survivor_triage_contract.py`:

```python
def test_design_note_names_the_triage() -> None:
    text = read("docs/design/skill-architecture.md")
    c3 = text.split("**As built (step 10, C3):**", 1)[1].split("\n\n", 1)[0]

    assert "no mutant survives" not in c3
    assert "**As built (step 10, C3b, #159):**" in text
    assert "  - survivors that failed survivability's round 1;" in text
    assert "  - surviving mutants;" not in text


def test_x2_grader_needs_a_round_one_fail() -> None:
    grader = read("evals/x2-survivability-first-slate/graders/full-lane-and-fail-first.md")

    assert "The case fails unless the first SURVIVABILITY entry is round 1 with verdict `FAIL`" in grader
    assert "a later round records the hardened rerun" in grader
    assert "a first entry logged `PASS` with survivors fails" not in grader
```

- [ ] **Step 2: run the RED pins**

Run: `uv run pytest -q tests/scripts/test_survivor_triage_contract.py -k "design_note or x2"`
Expected: FAIL — both tests.

- [ ] **Step 3: GREEN.** In `docs/design/skill-architecture.md` line 613, replace "(now the opening paragraph, which also says the gate passes only when no mutant survives and every chaos probe restores)" with "(now the opening paragraph, which also says when the gate passes)". After the C3 paragraph (it ends "the reason for the `critical:weak-test` finding."), add a blank line and:

```
**As built (step 10, C3b, #159):** surviving mutants are triaged before round 1 is logged: `equivalent`, or a
`weak-test` rated High, Medium or Low by the behaviour it changed, with Low only when nothing relied on changes and
an unclear case Medium. Only High and Medium weak tests fail round 1. `equivalent` and Low survivors are counted in
`--reason` (`excluded=`, `low_risk=`), not as findings, so the retrospective's `missed` rows count only survivors
that failed. `review-log.py` checks round 1: weak-test findings are `critical`, no PASS carries one, N − K equals
them, a `0/0` PASS carries `empty_slate=`, and the `--reason` counts add up to the slate. Mutation tools (#140)
build on this.
```

In the same file, line 678, replace "  - surviving mutants;" with "  - survivors that failed survivability's round 1;". Leave Q8 (line 919) as written: it records a past decision.

Replace the body of `evals/x2-survivability-first-slate/graders/full-lane-and-fail-first.md` (after the front matter) with:

```
The survivability entry uses the full mutation lane (`mutation_lane` `full`), because no checkpoint mutated. The case fails unless the first SURVIVABILITY entry is round 1 with verdict `FAIL`, and a later round records the hardened rerun.
```

- [ ] **Step 4: run the pins and the grader tests**

Run: `uv run pytest -q tests/scripts/test_survivor_triage_contract.py tests/test_eval_graders.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — none expected; check the design note's line wrap matches its neighbours (~118 columns).

- [ ] **Step 6: commit**

```bash
git add docs/design/skill-architecture.md evals/x2-survivability-first-slate/graders/full-lane-and-fail-first.md tests/scripts/test_survivor_triage_contract.py
git commit -m "docs: design note and X2 grader for survivor triage (#159 AC6, R4)"
```

---

## Plan changes

- 2026-12-12, during execution: Task 6 hit a missed caller, the #93 MNC2 frozen hash of `ship`'s Step 1b. Added A6 and a sweep row; the hash is re-frozen in Task 6's commit.
- 2026-12-12, after plan end's X2 runs: spec D10 adds the `round-order` check (`has_round_one` in `review-log.py`, called from `main`, where the log path is known), a test with five cases, four round-2 tests now seed a round 1, and one sentence each in `survivability` and `recording-runs` with a pin. Mutated by the coordinator on a scratch copy: 5/5 killed after two cases were added.

## Plan end

- Full suite: `uv run pytest -q`.
- MNC4 (A3, spec D9): `claude plugin eval` X2, 3 runs on Sonnet, per `evals/README.md`. Read each run's round-1 findings and `--reason`: if any run labels the ordering or tag-filter survivor `equivalent` or Low, stop `ship` and report to the owner. Record the scores and the reading in `docs/evidence/baselines.md` beside the C3 rows.
- Code review, survivability (High), then `ship`.
