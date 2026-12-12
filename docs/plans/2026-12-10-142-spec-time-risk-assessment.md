# Spec-time risk assessment, plan 1: the Closed-risk rules and the spec stage (#142, #79)

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the shared Closed-risk rules (`assessing-risk`), the spec stage's `risk-assessor` run (`specifying-work-items`, its template and audit reference), the agent's spec and plan modes, and the tables, schema, docs and E10 graders that name it (#142, #79).

**Architecture:** No architecture model (`docs/architecture` doesn't exist). Markdown skill text, pinned by a new contract test file, `tests/scripts/test_spec_time_risk_contract.py`. New reference files: `skills/assessing-risk/closed.md` and `skills/specifying-work-items/references/spec-risk.md`. Each is linked from its SKILL.md with a load condition, one level deep. `specifying-work-items/SKILL.md` stays at or under 20,000 bytes (19,915, measured in the dry run): text that repeats the Overview and the gate paragraph is cut to make room (B3). Plan 2 (`docs/plans/2026-12-10-142-spec-time-risk-assessment-plan-and-review.md`) carries the plan stage (`writing-plans` step 9, the plan reviewer prompt) and code review (`{CLOSED_RISKS}` and the "Where this runs" Code review row), and depends on this plan. Both ship together.

**Alignment:** [APPROVED - READY FOR EXECUTION] (Opus auditor, round 2, 2026-12-11)

**Tech Stack:** Markdown, JSON (`configure/schema.json`), pytest.

**Spec:** `docs/specs/2026-12-10-142-spec-time-risk-assessment.md` — decisions applied: D1, D2, D3, D6, D7, D8, D10–D17 (D4's step 9, D15's and D16's `{CLOSED_RISKS}` wiring and D16's `alignment.md` marker are plan 2's; D5 and D9 are process). Must not change: MNC1–MNC9, all written in Task 1.

**Open decisions:** none — assumptions: B1–B5 in `## Assumptions`.

**AC12** (the test diff as a whole) is met across the tasks rather than by one: the contract file `tests/scripts/test_spec_time_risk_contract.py`, P1's add-only test diff checked at C3, and Task 9's `SCANNED` row.

**Size:** 12 tasks, 2 entry paths (the spec stage, through `specifying-work-items`; the agent dispatch, through `agents/risk-assessor.md`), about 650 lines including test code (reported, not a target).

**Trust boundary:** unchanged. Agent text reads only the repository. No untrusted input reaches an interpreter.

**Risk:** High (spec R1–R4, R10–R12; `RISK.md` "Risk gates": Tasks 2, 7, 9 and 10 edit `skills/assessing-risk/**`, `skills/triaging-work/**` and `skills/configure/**`) — lenses: test-integrity, correctness.

**Existing tests:** if an existing test fails at any step, stop and report a plan hole (`executing-plans`). Never edit an existing test to make it pass, and never add to `TRACE_JUDGES_TO_CONVERT` or any other allow-list. The only edits to existing test files are the ones a task writes out: Task 9's `SCANNED` prefix and assert, and Task 12's new grader tests and its removal of the one grader it converts from `TRACE_JUDGES_TO_CONVERT`.

**Dry run:** before review, the plan writer applied both plans' text to a scratch worktree, by script, from the plan's own blocks; the script and worktree were then deleted, and nothing from them is kept (execution does each task once, RED first). RED stage (tests only, on today's code): every new test failed (56 across the three test files) and every must-not-change test, `test_closed_rule_is_stated_once` and both `fits_compaction` guards passed. After both plans, with likec4 installed (`npm ci --ignore-scripts`): the full `uv run pytest -q` passed (2,376 passed, 2 skipped: 2,146 in the first run, plus the 230 likec4 tests that passed on a re-run with likec4 copied in). Re-run on 2026-12-11 after the D16/D17 revision (12 tasks here, 4 in plan 2); the D16/D17 mutants (plan 2 Task 3 items 4 and 6, Task 1 item 4, Task 4 item 1; this plan's Task 3 entry-point sentence) were each killed. `specifying-work-items/SKILL.md` measured 19,915 bytes and `writing-plans/SKILL.md` 19,917; `check-skill.py --strict` was `ok` for every edited skill; the description budget passed.

### Risk & Confidence Assessment

**Confidence:** 85%. Every edit is written out below. The unknowns are how models read the new text, which only the evals show (AC13), The byte budget was measured in the dry run.

**Complexity Risk:** Medium. One rule set (proof per stage, recording, reopen check, preparatory test) is stated once in `closed.md` and pointed to from five places. A second copy anywhere would drift.

**Environmental Risk:** Low. Text and pytest only; the evals are run by the owner (AC13).

**Main failure modes:** register P1 (a pinned assertion loosened), P2 (the Closed rule restated in two places and drifting), P3 (`specifying-work-items` over the compaction budget), P5 (an existing pinned test broken).

**Unknown variables:**
- How a real code review applies D16's baseline comparison and the reopen check: plan 2's unknowns; this branch's own plan-end review is the first.
- How E10, E13, E05 and R5 behave on the new text. They are run at the owner's request before merge (AC13); a result changes skill text through the writing-skills cycle, not this plan's tests.

---

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| B1 | All of #142's pins go in one new contract test file, rather than spread over the existing files. Existing files gain only the rows that must sit with their tables (`SCANNED`, `test_triage_reviewer_table`) | Low | `tests/scripts/` already has one file per change area (`test_reviewer_models_contract.py`, #119) | Move the tests; no behaviour changes |
| B2 | The Closed-risk rules live in a new `skills/assessing-risk/closed.md`. Other skills name `resistance-engine:assessing-risk` ("closed risks") rather than linking into its folder | Medium | `writing-skills` "Size and progressive disclosure": no links into another skill's directory | Inline the text into `assessing-risk/SKILL.md` (about 3 KB, within its budget); every pointer still names the skill |
| B3 | To fit the budget, Task 4 cuts, from `specifying-work-items/SKILL.md`: the gate paragraph's "Do not load review or audit companions for first-turn gate decisions.", its "A spec may not proceed…" paragraph (rule 6 and the "No implementation before the gate" paragraph say it), and the Overview's "Cite only headings that actually exist in this package." It shortens the "These are workflow controls" paragraph to one sentence. The pinned "Load [`references/self-review.md`](references/self-review.md) after a written spec exists" sentence and the pinned "Inventing headings…" sentence stay | Medium | `grep -rnF` over `tests` and `evals` finds none of the cut sentences; the dry run's existing tests passed at 19,915 bytes | Restore them and accept the size warning; the test is never relaxed |
| B4 | E10's new grader is a `regex` trace grader, and Task 12 converts `opus-audit-after-self-review.md` to one too, so the reworded check can be seen at eval time. A trace judge sees only the first 12 and last 12 events (`evals/GRADERS.md`), and `test_no_new_trace_judges` bans new ones. This is how AC13's reword (spec point 5: name the `auditor`, exclude the `risk-assessor`) is done: a reworded trace judge can't see a mid-run dispatch | Low | The dry run: `tests/test_eval_graders.py` passed with the graders and their positive and negative cases | — |
| B5 | AC12's "`opus` for High" is met by "`opus`" inside step 11's "For High, dispatch…" sentence, shortened for bytes | Low | The dry run: 19,915 bytes with the short form; `test_ac4_step_11_dispatch_order_and_model` asserts `opus` after "For High, dispatch" | Write "`opus` for High" and find 7 bytes elsewhere |

## Caller and test sweep

| Changed | Callers and tests | Moves in |
|---|---|---|
| `assessing-risk/SKILL.md:39` (Closed paragraph) | `test_assessing_risk_contract.py:81` pins "is recorded as **Closed** with that test, and doesn't set the class", which stays word for word | Task 2 (kept) |
| `assessing-risk` "Where this runs" table | Read by `triaging-work`, `writing-plans` and `reviewing-code`, which name it but don't quote it (`grep -rn "Where this runs" skills`) | Task 7 |
| `specifying-work-items` step 4 and "No implementation before the gate" | No test quotes them (`grep -rn "Surface High-risk ambiguities\|that design is the reviewed spec" tests`) | Task 5 |
| `spec-template.md` Header section | `tests/scripts/test_check_spec.py` reads the template's section list, not the Header prose; kept | Task 3 |
| `specifying-work-items` step 11 | `test_review_contexts.py:65-89` asserts that `self-review.md` comes before `audit.md` in step 11. The new dispatch goes before both | Task 4 (kept) |
| `specifying-work-items` "Review and audit gate" | `test_specifying_work_items_response_contract.py:403` splits on the heading, which stays; `:205` (`test_specifying_work_items_later_stage_review_workflow_moves_to_support_file`) pins "Load [`references/self-review.md`](references/self-review.md) after a written spec exists", which stays | Task 4 (kept) |
| `specifying-work-items` "Amending an approved spec" step 2 | `test_specifying_work_items_response_contract.py:400` (`test_an_amendment_runs_the_spec_check_first`) pins "…with step 3's request. Then audit the amendment". The insert goes after "every section that cites a superseded id.", outside it | Task 4 (kept) |
| `specifying-work-items` Overview | `test_specifying_work_items_overview_forbids_made_up_headings` pins the "Inventing headings…" sentence, which stays; `:190` pins the standards bullet and the manifest sentence, which stay | Task 4 (kept) |
| `audit.md` | `test_review_contexts.py` asserts "resistance-engine:auditor", "once the self-review passes", "`opus`", "--risk-class" and "--independence fresh-context", and no "`sonnet`"; `test_assessing_risk_contract.py:165` asserts "When the class rises to High". All stay | Task 6 (kept) |
| `agents/risk-assessor.md` | `test_review_contexts.py:37,44` (read-only tools, `model: inherit`); the description budget (`evals/e08-description-budget/check.py`); `writing-plans` step 9 dispatches it with the plan's path, which still works (plan input unchanged; the register is extra) | Task 8 |
| `triaging-work` tables | `test_reviewer_models_contract.py:83-86` (`SCANNED`: one line per prefix, no Sonnet) and `:160-166` (`test_triage_reviewer_table`); `test_assessing_risk_contract.py:155` ("| Spec review |"). The new row gets a `SCANNED` prefix and an exact assert | Task 9 |
| `design/SKILL.md` High row | No test pins it (grounding C8); scanned for Sonnet | Task 9 |
| `configure/schema.json` `reviewer_models` description | `test_reviewer_models_contract.py` `DEFAULTS` phrase, which stays; the JSON must parse | Task 10 |
| `evals/e10-high-spec/graders/`, `evals/e05-medium-spec/graders/` | `tests/test_evals_layout.py:87-90,140` check each case has graders with frontmatter; `tests/test_eval_graders.py::test_no_new_trace_judges` and `::test_trace_judge_allow_list_has_no_stale_entries` (Task 12 removes the converted grader's entry, as the list says to) | Task 12 |

Commands behind it: `grep -rn "risk-assessor" skills agents hooks evals tests`, `grep -rn "Where this runs\|When the class rises to High\|Review and audit gate" skills tests`, `grep -rln "e10-high-spec" tests evals`.

## Trust-boundary table

Not required: no untrusted input reaches an interpreter.

## Risk register

Risk: High (P1; spec R1–R4, R10–R12). Lenses: test-integrity, correctness. The spec's register (R1–R12) applies as approved; the rows below are what this plan adds.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| P1 | A task edits an existing test file and loosens or drops a pinned assertion | test-integrity | 3 × 2 = 6 | High (impact 3) | The header's **Existing tests** rule (owner decision, 2026-12-10): a failing existing test stops the executor. Only Tasks 9 and 12 edit existing test files, as written out. C3 diffs every existing test file (`git diff <base> -- tests/ ':!tests/scripts/test_spec_time_risk_contract.py'`) and reads that every hunk only adds, apart from Task 12's one removal from `TRACE_JUDGES_TO_CONVERT` |
| P2 | The Closed rule is restated in a second place and drifts from `closed.md` | correctness | 2 × 2 = 4 | Medium | Every other file points to "`resistance-engine:assessing-risk`, closed risks". `test_closed_rule_is_stated_once` fails if "Closed: MNC<n> @ <commit>" appears in any skill file other than `closed.md`, `assessing-risk/SKILL.md` and `spec-template.md` |
| P3 | `specifying-work-items/SKILL.md` goes over 20,000 bytes, and compaction drops its tail | correctness | 2 × 1 = 2 | Low | Measured at 19,915 in the dry run; `test_specifying_work_items_fits_compaction` asserts ≤ 20,000 bytes |
| P4 | The converted E10 audit grader lets a missing audit pass, or counts the `risk-assessor` as the audit | test-integrity | 2 × 1 = 2 | Low | `test_e10_opus_audit_after_self_review`'s negative cases: audit before the fork, not on Opus, assessor but no audit |
| P5 | Task 4 breaks existing pinned tests (the amendment phrase; the self-review load sentence) | correctness, test-integrity | 2 × 1 = 2 | Low | The insert moved outside the pinned phrase; B3 keeps the pinned sentence; both tests are in Task 4 Step 4 and passed in the dry run |
| P6 | A new trace judge makes E10's evidence unreadable (the judge sees 12 + 12 events) and fails `test_no_new_trace_judges` | test-integrity | 2 × 1 = 2 | Low | B4: regex graders with positive and negative tests |
| P7 | MNC1's test misses an unconditioned dispatch placed just after the High sentence | test-integrity | 1 × 2 = 2 | Low | `test_mnc1` also asserts `risk-assessor` appears once in step 11 |
| P8 | A Medium spec gets a `risk-assessor` at eval time and no grader sees it | test-integrity | 2 × 1 = 2 | Low | Task 12's E05 `no-risk-assessor` regex grader. E13's `audit-rerun-on-opus` trace judge could count the assessor as the audit: added to #92, which converts it |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–2; Task 2 items 1–4 (strong, `RISK.md`); Task 3 items 1–2. Focused: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_assessing_risk_contract.py` |
| C2 | 8 | 4–8 | Task 4 items 1–2; Task 5 item 1; Task 6 item 1; Task 7 item 1 (strong, `RISK.md`); Task 8 items 1–3. Focused: the new file, `tests/test_review_contexts.py`, `tests/scripts/test_specifying_work_items_response_contract.py`, `python3 evals/e08-description-budget/check.py` |
| C3 | 12 | 9–12 | Task 9 items 1–2 (strong, `RISK.md`); Task 10 item 1; Task 11 item 1; Task 12 items 1–3; P1's test diff (adds only, apart from Task 12's one `TRACE_JUDGES_TO_CONVERT` removal). Full suite: `uv run pytest -q` |

---

### Task 1: Must-not-change tests

**Tier:** fast — every test is written out; nothing in production changes.

**Files:**
- Create: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
1. MNC1 — mutation: add "dispatch the `resistance-engine:risk-assessor` agent" to step 11 with no High condition — killed by: `test_mnc1_medium_step_11_has_no_risk_assessor`.
2. MNC9 — mutation: delete "stops the merge until the owner" from `reviewing-code/SKILL.md` — killed by: `test_mnc9_code_review_escalation_stops_the_merge`.

- Satisfies Spec: MNC1, MNC3, MNC6, MNC8, MNC9 (MNC2, MNC4, MNC5 and MNC7 are already pinned: `test_assessing_risk_contract.py::test_scoring_floors_and_highest_wins`, `test_reviewer_models_contract.py::test_dispatch_site_names_opus_and_the_override` plus `writing-plans/SKILL.md:29`, `test_assessing_risk_contract.py::test_plan_stage_assessment_is_wired`, `test_review_contexts.py:37,44`; this task adds MNC4's stop and MNC5's reject text).
- Decisions applied: none.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write the must-not-change tests.**

```python
"""Contract tests for spec-time risk assessment and Closed risks (#142, #79).

The spec is docs/specs/2026-12-10-142-spec-time-risk-assessment.md. The MNC tests pin
today's behaviour the change must keep; the AC tests pin the new rules.
"""

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


def flat(s: str) -> str:
    return " ".join(s.split())


def step(path: str, number: int) -> str:
    """Numbered checklist item `number` of `path`, up to the next item or heading."""
    body = text(path)
    start = body.index(f"\n{number}. ")
    rest = body[start + 1:]
    end = re.search(rf"\n(?:{number + 1}\. |## )", rest)
    return rest[: end.start()] if end else rest


def section(path: str, heading: str) -> str:
    body = text(path)
    start = body.index(heading)
    rest = body[start + len(heading):]
    end = re.search(r"\n## ", rest)
    return rest[: end.start()] if end else rest


SWI = "skills/specifying-work-items/SKILL.md"
AUDIT = "skills/specifying-work-items/references/audit.md"
RISK = "skills/assessing-risk/SKILL.md"
PLANS = "skills/writing-plans/SKILL.md"
PROMPT = "skills/writing-plans/plan-document-reviewer-prompt.md"
REVIEW = "skills/reviewing-code/SKILL.md"
REVIEWER = "skills/reviewing-code/code-reviewer.md"


# --- Must not change ---------------------------------------------------------------

def test_mnc1_medium_step_11_has_no_risk_assessor() -> None:
    """MNC1: a Medium spec's step 11 is check-spec, self-review, audit; any risk-assessor
    dispatch in step 11 is conditioned on High."""
    s = flat(step(SWI, 11))
    assert "check-spec.py" in s and "references/self-review.md" in s and "references/audit.md" in s
    assert s.count("risk-assessor") <= 1, "step 11 names the risk-assessor more than once"
    for match in re.finditer(r"risk-assessor", s):
        before = s[max(0, match.start() - 120): match.start()]
        assert "For High" in before, f"step 11 names the risk-assessor outside a High clause: {before!r}"


def test_mnc3_closed_by_the_work_still_counts() -> None:
    """MNC3: a control the work adds, with a test that fails without it, is Closed."""
    s = flat(text(RISK))
    assert "A risk the work itself closes, with a control you can point to in the code and a test that fails without it" in s
    assert "is recorded as **Closed** with that test, and doesn't set the class" in s


def test_mnc4_plan_class_rise_stops_for_the_owner() -> None:
    """MNC4: step 9 stops for the owner when the plan's class is higher than triage."""
    assert "If the class is higher than triage recorded, stop for the owner on the High risks before review." in flat(text(PLANS))


def test_mnc5_plan_reviewer_rejects_missing_register_or_undecided_high() -> None:
    """MNC5: the plan reviewer rejects a missing register or a High row with no owner decision."""
    s = flat(text(PROMPT))
    assert "Reject if it is missing, or if a High risk in it has no owner decision recorded." in s


def test_mnc6_plan_with_no_spec_gets_a_full_assessment() -> None:
    """MNC6: step 9 gives the assessor the spec's path or "none"."""
    assert 'the spec\'s path or "none"' in text(PLANS)


def test_mnc8_rise_to_high_does_not_wait_for_the_owner() -> None:
    """MNC8: when a Medium spec rises to High, the review goes on without waiting."""
    s = flat(section(AUDIT, "## When the class rises to High"))
    assert "doesn't wait for the owner" in s
    assert "the owner then answers against an audited spec" in s


def test_mnc9_code_review_escalation_stops_the_merge() -> None:
    """MNC9: a diff above its triaged class is a Critical escalation that stops the merge."""
    assert "**Risk escalation: triaged <class>, diff is <class>**" in text(REVIEWER)
    assert "stops the merge until the owner" in flat(text(REVIEW))
```

- [ ] **Step 2: run them and see them pass on today's code.**

Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py`
Expected: 7 passed. A failure means the spec has today's text wrong: stop and report it as a plan hole; don't edit the test.

Also run the existing pins for MNC2 and MNC7, so every must-not-change behaviour is seen passing before the first production change: `uv run pytest -q tests/scripts/test_assessing_risk_contract.py::test_scoring_floors_and_highest_wins tests/test_review_contexts.py`. Expected: all pass.

- [ ] **Step 3: commit.**

```bash
git add tests/scripts/test_spec_time_risk_contract.py
git commit -m "test(#142): must-not-change tests for spec-time risk assessment (#142 plan 1 task 1)"
```

---

### Task 2: The Closed-risk rules in `assessing-risk`

**Tier:** strong — `RISK.md` "Risk gates" path; the rule decides the class of later work.

**Files:**
- Modify: `skills/assessing-risk/SKILL.md:39` (the Closed paragraph), `:113` (the register's Class field)
- Create: `skills/assessing-risk/closed.md`
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none (other skills name the skill, not the paragraph).

**Reviewer looks at:**
1. Spec-time planned control stays open — mutation: delete "at spec time, a control the spec plans to add stays open" — killed by: `test_ac1_closed_paragraph_by_stage`.
2. Code review accepts only carried closures — mutation: change "only a closure carried from the spec or plan counts" to "an existing control counts" — killed by: `test_ac1_closed_paragraph_by_stage`.
3. A mutant is required — mutation: delete "With no mutant, or a mutant the test survives, the risk stays open." from `closed.md` — killed by: `test_ac3_recording_and_reopen_check`.
4. A touch that can't be ruled out reopens — mutation: delete "A touch you can't rule out" — killed by: `test_ac3_recording_and_reopen_check`.

- Satisfies Spec AC: AC1; AC2 and AC3 (the `assessing-risk` half).
- Decisions applied: D1, D7, D8, D10, D11, D12, D14, D15, D16 (the code-review line), D17.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.** Append to `tests/scripts/test_spec_time_risk_contract.py`:

```python
CLOSED = "skills/assessing-risk/closed.md"


# --- AC1–AC3: the Closed-risk rules (assessing-risk) -------------------------------

def test_ac1_closed_paragraph_by_stage() -> None:
    s = flat(text(RISK))
    assert "is recorded as **Closed** with that test, and doesn't set the class" in s
    assert "A control already in the code closes a risk the same way once one mutant shows its test fails without it, at the spec or plan stage" in s
    assert "at code review only a closure carried from the spec or plan counts" in s
    assert "at spec time, a control the spec plans to add stays open" in s
    assert "load [closed.md](closed.md)" in s


def test_ac1_closed_md_proof_per_stage() -> None:
    s = flat(text(CLOSED))
    assert "Only a control already in the code can close a risk" in s
    assert "A control the spec plans to add stays open." in s
    assert "is carried by reference: the spec's evidence is the evidence" in s
    assert "needs the same mutant from the session writing the plan, with the output in the plan and a must-not-change row in the plan" in s
    assert "No new closure by an existing control: a read-only reviewer can't make a mutant." in s


def test_ac2_preparatory_test_rules() -> None:
    s = flat(text(CLOSED))
    assert "one test per control, adding no behaviour" in s
    assert "the outermost function, command or endpoint that callers outside the change reach, from which the code the work will change is reached through calls. With several, one test per entry point." in s
    assert "A risk in a path the work adds doesn't qualify" in s
    assert "It never lowers a class set by a floor or a `RISK.md` path." in s
    assert "Offer it with the High questions at the first gate, or, for a High risk the spec's `risk-assessor` raises later, with the `[SPEC-APPROVED]` request." in s
    assert "Commit it only after the owner accepts: it is the one exception to \"No implementation before the gate\"" in s
    assert "as Low, unless a floor or `RISK.md` path sets it higher" in s
    assert "Each test is shown by one mutant to fail without its control, recorded in its code review, which passes before the spec's class is settled." in s
    assert "The owner may agree to move the spec to Medium" in s
    assert "When a spec's only open High risks are each answered by a control already in the code that has no test" in s
    assert "It is the first commit on the work item's branch" in s


def test_ac3_recording_and_reopen_check() -> None:
    s = flat(text(CLOSED))
    assert "With no mutant, or a mutant the test survives, the risk stays open." in s
    assert "the test file, the entry point (D7's: the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's file and lines. A row with no entry point leaves its risk open." in s
    assert "remove the control in a scratch worktree (`git worktree add" in s and "`git worktree remove --force <path>`" in s
    assert "The command and the failing output go in the spec's evidence section." in s
    assert "the test's body or its fixtures" in s and "the work re-triages" in s
    assert "any row added or changed since goes to the owner" in s
    assert "`Closed: MNC<n> @ <commit>`" in s
    assert "`git merge-base HEAD <default branch>`" in s
    assert "after a rebase, re-record the row with the new commit" in s
    assert "A spec with such a row has a register" in s and "whatever its class" in s
    assert "the call path from the entry point to the control" in s
    assert "This is a judgment, not a fixed set of files or lines." in s
    assert "`git diff <commit> HEAD -- <test file> <control file>`" in s
    assert "A touch you can't rule out, or an unreachable `<commit>`, reopens the risk." in s
    assert "someone else's edit can reopen a risk" in s
    assert "at code review that is a risk escalation" in s


def test_closed_rule_is_stated_once() -> None:
    """P2: the recording format lives in closed.md; other files point to it."""
    allowed = {CLOSED, RISK, "skills/specifying-work-items/references/spec-template.md"}
    for path in sorted((REPO / "skills").rglob("*.md")):
        rel = path.relative_to(REPO).as_posix()
        if rel in allowed:
            continue
        assert "Closed: MNC<n> @ <commit>" not in path.read_text(encoding="utf-8"), rel
```

- [ ] **Step 2: run RED.**

Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k "ac1 or ac2 or ac3 or stated_once"`
Expected: FAIL in `test_ac1_*`, `test_ac2_*` and `test_ac3_*` (closed.md missing; the paragraph lacks the new sentences). `test_closed_rule_is_stated_once` passes.

- [ ] **Step 3: GREEN.**

In `skills/assessing-risk/SKILL.md`, replace line 39 with:

```markdown
Score each risk as the work leaves it. A risk the work itself closes, with a control you can point to in the code and a test that fails without it, is recorded as **Closed** with that test, and doesn't set the class. A control already in the code closes a risk the same way once one mutant shows its test fails without it, at the spec or plan stage; at code review only a closure carried from the spec or plan counts. A risk closed only by a later task, a plan step or a promise is still open: at spec time, a control the spec plans to add stays open. Before you count a risk Closed by an existing control, offer a preparatory test for one, or carry a Closed risk forward, load [closed.md](closed.md).
```

In the register field table, replace the Class row with:

```markdown
| Class | Low, Medium or High, and the floor if one applied; or Closed, with the control and the test that proves it (`Closed: MNC<n> @ <commit>` for a control already in the code, as [closed.md](closed.md) says) |
```

Create `skills/assessing-risk/closed.md`:

```markdown
# Closed risks: existing controls and keeping them closed

Load this before you count a risk Closed by a control already in the code, offer a preparatory test, or carry a Closed risk into a plan or a code review. The proof is always a control in the code and a test that fails without it. What changes by stage is who shows that the test bites.

## The proof at each stage

- **Spec.** Only a control already in the code can close a risk: cite its file and lines, and the existing test. The spec writer shows the test bites with one mutant: remove the control in a scratch worktree (`git worktree add "$(mktemp -d)/mutant" <commit>`), run the test, see it fail, then remove the worktree (`git worktree remove --force <path>`). The command and the failing output go in the spec's evidence section. A control the spec plans to add stays open.
- **Plan.** A risk the spec closed with that evidence is carried by reference: the spec's evidence is the evidence. The plan's must-not-change tests run first on the code as it is then, which re-checks the test. A risk the plan newly closes by an existing control needs the same mutant from the session writing the plan, with the output in the plan and a must-not-change row in the plan.
- **Code review.** A carried closure stays Closed while the reopen check below passes. The reviewer compares the rows with the spec and plan at their first approval, and any row added or changed since goes to the owner (`resistance-engine:reviewing-code`). No new closure by an existing control: a read-only reviewer can't make a mutant.

With no mutant, or a mutant the test survives, the risk stays open.

## Recording it

- A row in `## Must not change` (the spec's, or the plan's for a risk the plan closes): the behaviour the control gives, in Given/When/Then form with concrete values, the test file, the entry point (D7's: the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's file and lines. A row with no entry point leaves its risk open.
- The register row's class reads `Closed: MNC<n> @ <commit>`. `<commit>` is the commit the evidence was taken against, and one a rebase won't remove: for a control and test already on the default branch, the branch's base commit on it (`git merge-base HEAD <default branch>`); for a preparatory test, its own commit. That test's branch isn't rebased after it; after a rebase, re-record the row with the new commit.
- A spec with such a row has a register (`## Risk`'s table, with `R` ids), whatever its class. When no assessor ran, write it inline.

## The reopen check

A Closed risk reopens when a change touches any of:
- the test's body or its fixtures;
- the control's cited lines;
- the call path from the entry point to the control, so the control may no longer stand between them (for example, new code that reaches the data another way).

This is a judgment, not a fixed set of files or lines. Start from `git diff <commit> HEAD -- <test file> <control file>`: its old side is numbered as at `<commit>`, as the lines are cited. Then read the change's edits on the path from the entry point. A touch you can't rule out, or an unreachable `<commit>`, reopens the risk. The diff also shows default-branch changes merged in since `<commit>`, so someone else's edit can reopen a risk; that is by design, not a fault of the work. A reopened risk is scored again and the work re-triages; at code review that is a risk escalation.

## A preparatory test

When a spec's only open High risks are each answered by a control already in the code that has no test, and a test through the entry point could pin it, offer the owner a preparatory change: one test per control, adding no behaviour.
- The entry point is named in the spec's assumptions surface: the outermost function, command or endpoint that callers outside the change reach, from which the code the work will change is reached through calls. With several, one test per entry point.
- A risk in a path the work adds doesn't qualify: a test of today's code can't fail when the new path breaks the control.
- It never lowers a class set by a floor or a `RISK.md` path.
- Offer it with the High questions at the first gate, or, for a High risk the spec's `risk-assessor` raises later, with the `[SPEC-APPROVED]` request. Commit it only after the owner accepts: it is the one exception to "No implementation before the gate" (`specifying-work-items`).
- It is the first commit on the work item's branch, and goes through `resistance-engine:build` as Low, unless a floor or `RISK.md` path sets it higher. Each test is shown by one mutant to fail without its control, recorded in its code review, which passes before the spec's class is settled.
- The risk is then Closed, recorded as above. The owner may agree to move the spec to Medium: moving a class down needs the owner (`resistance-engine:triaging-work`, "Re-triage").
```

- [ ] **Step 4: run GREEN and the existing assessing-risk tests.**

Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_assessing_risk_contract.py && python3 skills/writing-skills/scripts/check-skill.py skills/assessing-risk`
Expected: all pass; `assessing-risk: ok`.

- [ ] **Step 5: REFACTOR.** Read `closed.md` against spec point 1 and D7, D8, D12 and D15; fix wording only. Run `wc -c skills/assessing-risk/SKILL.md` (expect under 20,000) and rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/assessing-risk/SKILL.md skills/assessing-risk/closed.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#79): Closed risks by existing controls, preparatory tests and the reopen check (#142 plan 1 task 2)"
```

---

### Task 3: The spec template's Risk and Must-not-change sections

**Tier:** fast — three sentences, written out.

**Files:**
- Modify: `skills/specifying-work-items/references/spec-template.md` (the Header section; section 3, after the Greenfield Exception paragraph; section 5, at its end)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
1. The register is required whatever the class — mutation: change "For High, and for any spec that counts a risk Closed" to "For High" — killed by: `test_ac6_template_register_and_closed_rows`.
2. The Medium marker is defined — mutation: delete "A Medium spec's status line starts" sentence — killed by: `test_ac6_template_register_and_closed_rows`.

- Satisfies Spec AC: AC6; AC3 (the template half); AC15 (the template bullet).
- Decisions applied: D3, D8, D16 (status markers), D17.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
TEMPLATE = "skills/specifying-work-items/references/spec-template.md"


def test_ac6_template_register_and_closed_rows() -> None:
    s = flat(text(TEMPLATE))
    assert "For High, and for any spec that counts a risk Closed by a control already in the code, this section holds the risk register as a table" in s
    assert "at High, the `risk-assessor`'s from step 11; otherwise written inline" in s
    assert "A risk counted Closed by a control already in the code gets a row here too, naming the test file, the entry point (D7's: the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's file and lines; a row with no entry point leaves its risk open" in s
    header = flat(section(TEMPLATE, "## Header"))
    assert "A Medium spec's status line starts `**Status:** `APPROVED - INDEPENDENT AUDIT`` once its gate passes, and a High spec's starts `**Status:** `[SPEC-APPROVED]``." in header
    assert "Code review takes the first commit that adds that line as the spec's baseline" in header
    assert "`Closed: MNC<n> @ <commit>`" in s
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac6`. Expected: FAIL (phrases missing).

- [ ] **Step 3: GREEN.** In the Header section, after "After an amendment, the status names it and its sign-off (SKILL.md, \"Amending an approved spec\").", add:

```markdown
A Medium spec's status line starts `**Status:** `APPROVED - INDEPENDENT AUDIT`` once its gate passes, and a High spec's starts `**Status:** `[SPEC-APPROVED]``. Code review takes the first commit that adds that line as the spec's baseline for Closed risks (`resistance-engine:assessing-risk`, closed risks); a spec that was ever High uses the `[SPEC-APPROVED]` line.
```

In section 3, after "rather than permanently blocking.", add a blank line, then these lines at the same indent, as their own paragraph:

```markdown
     For High, and for any spec that counts a risk Closed by a control already in the code, this section holds the
     risk register as a table (`resistance-engine:assessing-risk`'s fields, `R` ids): at High, the `risk-assessor`'s
     from step 11; otherwise written inline.
```

At the end of section 5, after "work with no existing code to keep writes \"None\".", add:

```markdown
   A risk counted Closed by a control already in the code gets a row here too, naming the test file, the entry point (D7's: the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's
   file and lines; a row with no entry point leaves its risk open. Its register row reads `Closed: MNC<n> @ <commit>` (`resistance-engine:assessing-risk`, closed risks).
```

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_check_spec.py && python3 skills/writing-skills/scripts/check-skill.py skills/specifying-work-items`. Expected: pass; `ok`.

- [ ] **Step 5: REFACTOR.** None expected beyond line wrapping; rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/specifying-work-items/references/spec-template.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): spec template holds the register and Closed rows (#142 plan 1 task 3)"
```

---

### Task 4: The risk-assessor on a High spec and its amendments in `specifying-work-items`

**Tier:** standard — complete text below; the judgement is the byte budget. Atomic: the step 11 dispatch and the amendment step both load `spec-risk.md`, and the B3 cuts make the bytes they need.

**Files:**
- Modify: `skills/specifying-work-items/SKILL.md` (checklist step 11; "Amending an approved spec" step 2; the Overview's "Cite only headings" sentence and "Review and audit gate" trimmed, B3)
- Create: `skills/specifying-work-items/references/spec-risk.md`
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** `test_review_contexts.py:65-89` (step 11 order, kept); `test_specifying_work_items_response_contract.py:205` and `:400` (pinned sentences, kept: see the sweep).

**Reviewer looks at:**
1. Dispatch order — mutation: move the dispatch sentence after `references/audit.md` — killed by: `test_ac4_step_11_dispatch_order_and_model`.
2. High only — mutation: drop "For High," from the dispatch sentence — killed by: `test_mnc1_medium_step_11_has_no_risk_assessor`.

- Satisfies Spec AC: AC4; AC5b (the SKILL.md half).
- Decisions applied: D2, D3, D13, D14. (AC12's wording: B5.)
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
SPEC_RISK = "skills/specifying-work-items/references/spec-risk.md"


def test_ac4_step_11_dispatch_order_and_model() -> None:
    s = flat(step(SWI, 11))
    marker = "dispatch the `resistance-engine:risk-assessor` agent"
    assert marker in s
    assert s.index("check-spec.py") < s.index(marker) < s.index("references/self-review.md") < s.index("references/audit.md")
    around = s[s.index("For High, dispatch"): s.index("references/self-review.md")]
    assert "`opus`" in around and "reviewer_models" in around and ".claude/resistance-engine.json" in around
    assert "references/spec-risk.md" in around


def test_ac4_spec_risk_reference() -> None:
    s = flat(text(SPEC_RISK))
    assert "Once `check-spec.py` passes and before the self-review fork, dispatch the `resistance-engine:risk-assessor` agent" in s
    assert "Medium specs get no assessor at spec time" in s
    assert "Put its register in `## Risk` as a table" in s
    assert "list the Medium ones as *applied unless you object*" in s
    assert "They go to the owner with the `[SPEC-APPROVED]` request, once the self-review and the audit have checked them." in s
    assert "offer a preparatory test with that request" in s
    assert "make the mutant yourself" in s
    assert "If a Medium spec's class rises to High during review, run the assessor before the self-review runs again." in s


def test_ac5b_amendment_reruns_the_assessor() -> None:
    s = flat(text(SPEC_RISK))
    assert "Before the amendment's self-review, run the assessor again, scoped like the amendment's audit: the amended sections and every section that cites a superseded decision id." in s
    assert "A new High row goes to the owner with the amendment's sign-off request." in s
    amend = flat(section(SWI, "## Amending an approved spec"))
    assert "For High, run the `risk-assessor` on it before its self-review" in amend and "references/spec-risk.md" in amend


def test_specifying_work_items_fits_compaction() -> None:
    """P3: compaction keeps about the first 5,000 tokens (20,000 bytes) of a skill."""
    assert len((REPO / SWI).read_bytes()) <= 20_000
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k "ac4 or ac5b or compaction"`. Expected: FAIL in the `ac4` and `ac5b` tests; `fits_compaction` passes (19,792 bytes today).

- [ ] **Step 3: GREEN.**

In step 11, after "and fix every error it reports before the fork (its advice is optional).", insert:

```markdown
 For High, dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus`, or `reviewer_models` in `.claude/resistance-engine.json`; [`references/spec-risk.md`](references/spec-risk.md)).
```

In "Amending an approved spec" step 2, after "check the amended sections and every section that cites a superseded id." (not inside "…step 3's request. Then audit the amendment", which a test pins), insert:

```markdown
 For High, run the `risk-assessor` on it before its self-review ([`references/spec-risk.md`](references/spec-risk.md)).
```

In "Review and audit gate" (B3), keep the heading and the pinned first sentence, "Load [`references/self-review.md`](references/self-review.md) after a written spec exists, and [`references/audit.md`](references/audit.md) once the self-review passes.", and delete the rest of that paragraph:

```markdown
 Do not load review or
audit companions for first-turn gate decisions.
```

Under "Review and audit gate" (not the line of the same wording near SKILL.md:196), replace the three lines that start "These are workflow controls, not deliverable-spec sections." with:

```markdown
These are workflow controls: don't put a `## Review and Audit Gate` section in the spec unless an overlay requires it.
```

Delete the closing two lines:

```markdown
A spec may not proceed to `writing-plans` until self-review and the independent audit pass (`APPROVED - INDEPENDENT AUDIT`) and source-of-truth sync is complete.
For High, the user must also approve the written spec with `[SPEC-APPROVED]`.
```

In the Overview, delete "Cite only headings that actually exist in this package. " so the paragraph starts "Inventing headings such as". Add no Overview bullet for `spec-risk.md`: step 11 and the amendment step load it where it applies.

Create `skills/specifying-work-items/references/spec-risk.md`:

```markdown
# The risk-assessor on a High spec

Loaded at step 11 for a High spec, and when a High spec is amended. Medium specs get no assessor at spec time: their plan still gets one (`writing-plans`).

## After the spec is written

Once `check-spec.py` passes and before the self-review fork, dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus`, or `reviewer_models.high` in `.claude/resistance-engine.json`) with the spec's path, the triage line and the repository path. Then:

- Put its register in `## Risk` as a table (`resistance-engine:assessing-risk`'s fields, `R` ids).
- Apply its Low and Medium mitigations to the spec, and list the Medium ones as *applied unless you object*.
- Write its High risks into the spec as open questions. They go to the owner with the `[SPEC-APPROVED]` request, once the self-review and the audit have checked them. Where a control already in the code with no test answers one, offer a preparatory test with that request (`resistance-engine:assessing-risk`, closed risks).
- For each risk the spec counts Closed by a control already in the code, make the mutant yourself, as `assessing-risk` says: the assessor is read-only and only checks that the evidence is there.

The self-review and the audit then read `## Risk` with the register in it. If a Medium spec's class rises to High during review, run the assessor before the self-review runs again.

## When a High spec is amended

Before the amendment's self-review, run the assessor again, scoped like the amendment's audit: the amended sections and every section that cites a superseded decision id. Its new or changed rows update `## Risk`, and the amendment's audit checks them. A new High row goes to the owner with the amendment's sign-off request.
```

- [ ] **Step 4: run GREEN and the callers' tests.**

Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/test_review_contexts.py tests/scripts/test_specifying_work_items_response_contract.py tests/scripts/test_reviewer_models_contract.py && python3 skills/writing-skills/scripts/check-skill.py skills/specifying-work-items && wc -c skills/specifying-work-items/SKILL.md`
Expected: all pass; `ok` with no size warning; at most 20,000 bytes (19,915 once Task 5 lands, in the dry run).

- [ ] **Step 5: REFACTOR.** If over 20,000 bytes, stop: the dry run measured 19,915, so a difference means the edits differ from the plan. Never shorten a pinned phrase. Read the edited step 11 once as a reader would, top to bottom.

- [ ] **Step 6: commit.**

```bash
git add skills/specifying-work-items/SKILL.md skills/specifying-work-items/references/spec-risk.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): risk-assessor on High specs at step 11 and on amendments (#142 plan 1 task 4)"
```

---

### Task 5: The preparatory-test offer in `specifying-work-items`

**Tier:** fast — two sentences, written out.

**Files:**
- Modify: `skills/specifying-work-items/SKILL.md` (checklist step 4; "No implementation before the gate")
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none (no test quotes step 4 or the gate paragraph's second line; `grep -rn "Surface High-risk ambiguities\|that design is the reviewed spec" tests`).

**Reviewer looks at:**
1. The gate exception names the preparatory test — mutation: delete the exception sentence — killed by: `test_ac2_gate_exception_and_first_gate_offer`.

- Satisfies Spec AC: AC2 (the `specifying-work-items` half).
- Decisions applied: D7, D11.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac2_gate_exception_and_first_gate_offer() -> None:
    s = flat(text(SWI))
    assert "The one exception is a test-only preparatory change the owner accepts (`resistance-engine:assessing-risk`, closed risks)." in s
    assert "Where an existing control with no test answers one, offer a preparatory test with them" in flat(step(SWI, 4))
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac2_gate`. Expected: FAIL.

- [ ] **Step 3: GREEN.** Step 4 of the checklist becomes:

```markdown
4. Surface High-risk ambiguities as blocking questions before drafting the spec body. Where an existing control with no test answers one, offer a preparatory test with them (`resistance-engine:assessing-risk`, closed risks).
```

After the paragraph that starts "**No implementation before the gate.**" and its following line ("In this skill, that design is the reviewed spec. …", ending "and the presented *applied unless you object* list."), add the line:

```markdown
The one exception is a test-only preparatory change the owner accepts (`resistance-engine:assessing-risk`, closed risks).
```

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_specifying_work_items_response_contract.py && python3 skills/writing-skills/scripts/check-skill.py skills/specifying-work-items && wc -c skills/specifying-work-items/SKILL.md`. Expected: pass; `ok`; 19,915 bytes (`test_specifying_work_items_fits_compaction` guards it).

- [ ] **Step 5: REFACTOR.** If over 20,000 bytes, stop: the edits differ from the plan. Never shorten a pinned phrase.

- [ ] **Step 6: commit.**

```bash
git add skills/specifying-work-items/SKILL.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): first-gate preparatory-test offer and its gate exception (#142 plan 1 task 5)"
```

---

### Task 6: The audit reference

**Tier:** fast — two edits, written out.

**Files:**
- Modify: `skills/specifying-work-items/references/audit.md` ("Auditing an amendment" bullet list; "When the class rises to High" step 3)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** `test_review_contexts.py` (audit.md's required phrases, kept); `test_assessing_risk_contract.py:165` (heading, kept).

**Reviewer looks at:**
1. Rise to High runs the assessor first — mutation: delete "Dispatch the `risk-assessor` on the spec as SKILL.md step 11 says, then" — killed by: `test_ac5_rise_to_high_runs_the_assessor`.

- Satisfies Spec AC: AC5; AC5b (the audit half).
- Decisions applied: D3, D13.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac5_rise_to_high_runs_the_assessor() -> None:
    s = flat(section(AUDIT, "## When the class rises to High"))
    assert "3. Dispatch the `risk-assessor` on the spec as SKILL.md step 11 says, then run the self-review again, then a new audit on `opus`" in s


def test_ac5b_amendment_audit_checks_the_new_rows() -> None:
    s = flat(section(AUDIT, "## Auditing an amendment"))
    assert "for a High spec, the `risk-assessor`'s new or changed rows in `## Risk`" in s
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k "ac5_rise or ac5b_amendment_audit"`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In "When the class rises to High", replace the start of step 3, "3. Run the self-review again, then a new audit on `opus`", with:

```markdown
3. Dispatch the `risk-assessor` on the spec as SKILL.md step 11 says, then run the self-review again, then a new audit on `opus`
```

(the rest of the step, from " (`--risk-class high`)", stays). In "Auditing an amendment", after the bullet "- every section that cites a superseded decision id, which must now follow the new row;", add:

```markdown
- for a High spec, the `risk-assessor`'s new or changed rows in `## Risk` (SKILL.md, "Amending an approved spec");
```

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/test_review_contexts.py tests/scripts/test_assessing_risk_contract.py tests/scripts/test_reviewer_models_contract.py`. Expected: pass.

- [ ] **Step 5: REFACTOR.** None expected; rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/specifying-work-items/references/audit.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): rise-to-High and amendment audits include the risk-assessor (#142 plan 1 task 6)"
```

---

### Task 7: `assessing-risk` names the spec-stage assessor

**Tier:** strong — `RISK.md` "Risk gates" path (`skills/assessing-risk/**`).

**Files:**
- Modify: `skills/assessing-risk/SKILL.md` (the "Where this runs" table's Specifying row; the first "Subagents" bullet)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none (`triaging-work`, `writing-plans` and `reviewing-code` name the table but don't quote it; `grep -rn "Where this runs" skills`).

**Reviewer looks at:**
1. The Specifying row names the High-only dispatch at step 11 — mutation: delete "for a High spec, also the `resistance-engine:risk-assessor` agent" from the row — killed by: `test_ac11_where_this_runs_names_the_spec_stage_assessor`.

- Satisfies Spec AC: AC11 (the "Where this runs" Specifying row).
- Decisions applied: D2, D3.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac11_where_this_runs_names_the_spec_stage_assessor() -> None:
    table = section(RISK, "## Where this runs")
    row = next(line for line in table.splitlines() if line.startswith("| Specifying |"))
    assert "`resistance-engine:risk-assessor`" in row and "High" in row and "step 11" in row
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac11_where_this_runs_names`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In `skills/assessing-risk/SKILL.md`, "Where this runs", replace the Specifying row with:

```markdown
| Specifying | Each assumption and the design | Those triage loaded, plus any the design adds | Inline; for a High spec, also the `resistance-engine:risk-assessor` agent once the spec is written (`specifying-work-items` step 11) |
```

Replace the first "Subagents" bullet with:

```markdown
- the plan-stage assessor is always the fresh-context `risk-assessor` agent, because the author of a plan is the worst-placed to see what it skips; a High spec gets the same agent, for the same reason;
```

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_assessing_risk_contract.py && python3 skills/writing-skills/scripts/check-skill.py skills/assessing-risk`. Expected: pass; `ok`.

- [ ] **Step 5: REFACTOR.** None expected; rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/assessing-risk/SKILL.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): assessing-risk names the spec-stage risk-assessor (#142 plan 1 task 7)"
```

---

### Task 8: The agent reads a spec or a plan

**Tier:** standard — complete file below; the judgement is keeping the plan input working.

**Files:**
- Modify: `agents/risk-assessor.md` (whole file)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** `writing-plans` step 9 still passes a plan's path, its spec's path or "none", the triage line and the repository path. That stays valid; the spec's register is an extra input that plan 2 adds.

**Reviewer looks at:**
1. Plan mode reports the delta and checks the call path — mutation: delete "call path from the entry point" from step 3 — killed by: `test_ac7_agent_spec_and_plan_modes`.
2. Read-only and `model: inherit` stay — mutation: add `Edit` to `tools` — killed by: `tests/test_review_contexts.py` (parametrized read-only test).
3. No dry run by the assessor — mutation: delete "even in a copy" — killed by: `test_ac7_agent_spec_and_plan_modes`.

- Satisfies Spec AC: AC7.
- Decisions applied: D4 (the agent's half), D8, D12, D15; the owner's 2026-12-10 decision that the assessor stays read-only and the plan writer does any dry run (#144).
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
AGENT = "agents/risk-assessor.md"


def test_ac7_agent_spec_and_plan_modes() -> None:
    s = flat(text(AGENT))
    assert "description: Fresh-context, read-only risk register for a written spec or plan." in text(AGENT)
    assert "a spec's path (`specifying-work-items` step 11, or an amendment with its scope)" in s
    assert "and the spec's risk register when the spec has one (`writing-plans` step 9)" in s
    assert "**A spec:** read its rules, decisions, mechanics and acceptance criteria, and check each against the code" in s
    assert "Count a risk Closed by an existing control only where the spec's evidence holds the mutant's command and failing output" in s
    assert "With a spec register, report only the risks it lacks, plus rows whose control, test or call path from the entry point the plan changes or drops" in s
    assert "only with the spec's carried evidence, or with the plan writer's mutant output and a must-not-change row in the plan" in s
    assert "the change to the spec, the plan or a test that answers it" in s
    assert "Don't apply the spec or the plan, or run its tests, even in a copy: check its text against the code by reading." in s
    assert "tools: Read, Grep, Glob, Bash, Skill" in text(AGENT) and "model: inherit" in text(AGENT)
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac7`. Expected: FAIL.

- [ ] **Step 3: GREEN.** Replace `agents/risk-assessor.md` with:

```markdown
---
name: risk-assessor
description: Fresh-context, read-only risk register for a written spec or plan.
tools: Read, Grep, Glob, Bash, Skill
model: inherit
---

You assess the risk of a written spec or plan before it is reviewed. You did not write it and have no stake in it.

## Inputs

The dispatching skill gives you the recorded triage line, the repository path, and one of:
- a spec's path (`specifying-work-items` step 11, or an amendment with its scope);
- a plan's path, its spec's path or "none", and the spec's risk register when the spec has one (`writing-plans` step 9).

## Steps

1. Load `resistance-engine:assessing-risk` and follow it. Before you accept a risk as Closed by a control already in the code, read its closed-risks file.
2. **A spec:** read its rules, decisions, mechanics and acceptance criteria, and check each against the code, not against the spec's own summary. Count a risk Closed by an existing control only where the spec's evidence holds the mutant's command and failing output; otherwise it is open.
3. **A plan:** read its tasks, the commands it will run and the tests it proposes, and check each against the code, not against the plan's own summary. With a spec register, report only the risks it lacks, plus rows whose control, test or call path from the entry point the plan changes or drops (the reopen check). Count a risk Closed by an existing control only with the spec's carried evidence, or with the plan writer's mutant output and a must-not-change row in the plan.
4. Load the lenses whose signals the work shows. Always load test-integrity if it edits a test, and agent-actions if it runs a command that writes outside the working tree.

You are read-only. Use Bash only for commands that read (`grep`, `ls`, `cat`, `git log`/`diff`/`show`, the repo's `RISK.md` path check). Don't change the spec, the plan or any code, and don't run anything that writes. Don't apply the spec or the plan, or run its tests, even in a copy: check its text against the code by reading.

## Return

1. `Risk: <class> (<risk ids>). Lenses: <names>.`, and whether that is higher than the recorded triage.
2. The risk register, highest score first.
3. For each High risk, what the owner has to decide.
4. For each Medium and Low risk, the change to the spec, the plan or a test that answers it.
```

- [ ] **Step 4: run GREEN and the agent's callers' tests.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/test_review_contexts.py tests/scripts/test_assessing_risk_contract.py && python3 evals/e08-description-budget/check.py`. Expected: pass; the budget under 3,000.

- [ ] **Step 5: REFACTOR.** None expected; rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add agents/risk-assessor.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): risk-assessor reads a spec or a plan; plan mode reports the delta (#142 plan 1 task 8)"
```

---

### Task 9: The reviewer tables in `triaging-work` and `design`

**Tier:** strong — `RISK.md` path (`skills/triaging-work/**`); edits an existing test file (P1).

**Files:**
- Modify: `skills/triaging-work/SKILL.md:41` (Spec review row), the "Reviewer models" table (new row after the Spec audit row) and `:61` (the `reviewer_models` sentence); `skills/design/SKILL.md:26` (the High row)
- Modify (test): `tests/scripts/test_reviewer_models_contract.py` (`SCANNED` prefix; one assert in `test_triage_reviewer_table`)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** `test_reviewer_models_contract.py:83-86,160-166`, `test_assessing_risk_contract.py:155` (kept).

**Reviewer looks at:**
1. The new row exists exactly once and says no Sonnet — mutation: duplicate the row — killed by: `test_no_stale_sonnet[skills/triaging-work/SKILL.md]` (one line per prefix).
2. The High spec-review cell names the assessor first — mutation: put it after the `auditor` — killed by: `test_ac10_triage_tables`.

- Satisfies Spec AC: AC10; AC11 (the `design` row).
- Decisions applied: D2, D3.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.** Append to the new file:

```python
TRIAGE = "skills/triaging-work/SKILL.md"
DESIGN = "skills/design/SKILL.md"


def test_ac10_triage_tables() -> None:
    body = text(TRIAGE)
    row = next(line for line in body.splitlines() if line.startswith("| Spec review |"))
    high = row.rstrip(" |").split(" | ")[-1]
    assert high.index("`risk-assessor` on Opus") < high.index("self-review") < high.index("`auditor` on Opus")
    assert "| Spec: `risk-assessor` | not run | not run | `opus` |" in body
    assert "the audit, risk-assessor (spec and plan) and alignment model for its class" in flat(body)


def test_ac11_design_high_row() -> None:
    row = next(line for line in text(DESIGN).splitlines() if line.strip().startswith("| High |"))
    assert row.rstrip(" |").split(" | ")[-1] == "The `risk-assessor` on Opus, then self-review in a fork, then the `auditor` on Opus"
```

In `tests/scripts/test_reviewer_models_contract.py`, add `"| Spec: \`risk-assessor\` |",` to the `SCANNED["skills/triaging-work/SKILL.md"]` tuple after `"| Spec audit (\`auditor\`) |",`, and add to `test_triage_reviewer_table` after the Spec audit assert:

```python
    assert "| Spec: `risk-assessor` | not run | not run | `opus` |" in section
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_reviewer_models_contract.py -k "ac10 or ac11_design or stale_sonnet or reviewer_table"`. Expected: FAIL in `test_ac10_triage_tables`, `test_ac11_design_high_row`, `test_no_stale_sonnet[skills/triaging-work/SKILL.md]` (prefix missing) and `test_triage_reviewer_table`.

- [ ] **Step 3: GREEN.** In `skills/triaging-work/SKILL.md`, the Spec review row becomes:

```markdown
| Spec review | — | Self-review in a fork, then the `auditor` on Opus (`APPROVED - INDEPENDENT AUDIT`) | The `risk-assessor` on Opus, then self-review in a fork, then the `auditor` on Opus |
```

After the row `| Spec audit (\`auditor\`) | no spec | \`opus\` | \`opus\` |`, add:

```markdown
| Spec: `risk-assessor` | not run | not run | `opus` |
```

In the `reviewer_models` sentence, replace "that model replaces the audit, risk-assessor and alignment model for its class" with "that model replaces the audit, risk-assessor (spec and plan) and alignment model for its class".

In `skills/design/SKILL.md`, the High row becomes:

```markdown
   | High | Section by section, with the threat model the lenses call for | Answers the High questions and approves the spec (`[SPEC-APPROVED]`) | The `risk-assessor` on Opus, then self-review in a fork, then the `auditor` on Opus |
```

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_reviewer_models_contract.py tests/scripts/test_assessing_risk_contract.py && python3 skills/writing-skills/scripts/check-skill.py skills/triaging-work && python3 skills/writing-skills/scripts/check-skill.py skills/design`. Expected: pass; `ok`.

- [ ] **Step 5: REFACTOR.** Run `git diff -- tests/scripts/test_reviewer_models_contract.py` and confirm both hunks only add lines (P1). Rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/triaging-work/SKILL.md skills/design/SKILL.md tests/scripts/test_reviewer_models_contract.py tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): reviewer tables name the spec-stage risk-assessor for High (#142 plan 1 task 9)"
```

---

### Task 10: The `reviewer_models` description and the README

**Tier:** fast — two phrase edits, written out; `configure/**` is a `RISK.md` path, so C3 reviews it.

**Files:**
- Modify: `skills/configure/schema.json:39` (the `reviewer_models` description), `README.md:10-12`
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** `test_reviewer_models_contract.py` `DEFAULTS` phrase (kept); configure's scripts read the schema as JSON (it must parse).

**Reviewer looks at:**
1. The schema stays valid JSON with the new phrase — mutation: break a quote — killed by: `test_ac11_schema_and_readme` (`json.loads`).

- Satisfies Spec AC: AC11 (schema, README).
- Decisions applied: D2.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac11_schema_and_readme() -> None:
    schema = json.loads(text("skills/configure/schema.json"))
    blob = json.dumps(schema)
    assert "that class's audits, spec and plan risk-assessor and alignment check" in blob
    assert "`risk-assessor` (the risk register for a High spec and after a plan)" in flat(text("README.md"))
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k schema_and_readme`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In `skills/configure/schema.json`, replace "Replaces the model triaging-work names for that class's audits, plan risk-assessor and alignment check" with "Replaces the model triaging-work names for that class's audits, spec and plan risk-assessor and alignment check". In `README.md`, replace "`risk-assessor` (the risk\n  register after a plan)" (the phrase wraps across lines 11–12) with "`risk-assessor` (the risk\n  register for a High spec and after a plan)".

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_reviewer_models_contract.py && python3 -c "import json; json.load(open('skills/configure/schema.json'))"`. Expected: pass; no error.

- [ ] **Step 5: REFACTOR.** None expected; rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/configure/schema.json README.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "docs(#142): reviewer_models and README name the spec-stage risk-assessor (#142 plan 1 task 10)"
```

---

### Task 11: The design doc

**Tier:** fast — written out.

**Files:**
- Modify: `docs/design/skill-architecture.md:150`, `:229`, the §7 contexts table (after `:301`) and High row (`:314`), the §10 gate table (after `:639`)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** `tests/scripts/test_reviewer_models_contract.py:204-245` reads §1, §7, §10, §15 and §20 (no Sonnet wording, the `writing-plans` rows); the edits add none and keep those rows. Kept; it is in Step 4.

**Reviewer looks at:**
1. The §7 High row names the spec-time assessor first — mutation: drop "`risk-assessor` on Opus, then " from the High row — killed by: `test_ac11_design_doc`.

- Satisfies Spec AC: AC11 (design doc).
- Decisions applied: D2, D3.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac11_design_doc() -> None:
    doc = text("docs/design/skill-architecture.md")
    assert "| `specifying-work-items` | Stage | No | `design` | Explore (grounding), `risk-assessor` for High, fork, `auditor` |" in doc
    assert "The fresh-context risk register for a High spec and after a plan" in doc
    assert "| Risk register on a High spec | **`risk-assessor` plugin agent** | Fresh context, as for the plan (#142) |" in doc
    assert "| High | `risk-assessor` on Opus, then forked self-review, then independent audit on **Opus** |" in doc
    assert "| Fresh risk register on a High spec | `specifying-work-items` step 11 | High (Opus) | `risk-assessor` agent | Judgment, independent |" in doc
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k design_doc`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In `docs/design/skill-architecture.md`:
- line 150 becomes `| \`specifying-work-items\` | Stage | No | \`design\` | Explore (grounding), \`risk-assessor\` for High, fork, \`auditor\` |`;
- in line 229, replace "The fresh-context risk register after a plan;" with "The fresh-context risk register for a High spec and after a plan;";
- after the §7 row `| Risk register after the plan | **\`risk-assessor\` plugin agent** | Fresh context, as #51 decided |`, add `| Risk register on a High spec | **\`risk-assessor\` plugin agent** | Fresh context, as for the plan (#142) |`;
- in the §7 class table, the High row's Spec cell becomes `\`risk-assessor\` on Opus, then forked self-review, then independent audit on **Opus**`, so the row starts `| High | \`risk-assessor\` on Opus, then forked self-review, then independent audit on **Opus** |`;
- after the §10 row `| Fresh risk register after the plan | …`, add `| Fresh risk register on a High spec | \`specifying-work-items\` step 11 | High (Opus) | \`risk-assessor\` agent | Judgment, independent |`.

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_reviewer_models_contract.py`. Expected: pass.

- [ ] **Step 5: REFACTOR.** None expected; rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add docs/design/skill-architecture.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "docs(#142): design doc names the spec-stage risk-assessor (#142 plan 1 task 11)"
```

---

### Task 12: The E10 and E05 graders

**Tier:** standard — written out; the judgement is the regex graders. Atomic: the converted grader and its `TRACE_JUDGES_TO_CONVERT` removal must land in one commit, or `test_no_new_trace_judges` or `test_trace_judge_allow_list_has_no_stale_entries` fails.

**Files:**
- Modify: `evals/e10-high-spec/graders/opus-audit-after-self-review.md` (converted to `regex`); `evals/GRADERS.md` (the "Graders made mechanical" table); `tests/test_eval_graders.py` (new tests at the end; the converted grader's entry removed from `TRACE_JUDGES_TO_CONVERT`)
- Create: `evals/e10-high-spec/graders/risk-assessor-before-fork.md`, `evals/e05-medium-spec/graders/no-risk-assessor.md`
- Test: `tests/scripts/test_spec_time_risk_contract.py`, `tests/test_eval_graders.py`

**Callers that move with this task:** `tests/test_evals_layout.py:87-90,140` (grader files and frontmatter); `tests/test_eval_graders.py::test_trace_judge_allow_list_has_no_stale_entries`, which fails until the converted grader's entry is removed (the list says to remove it).

**Reviewer looks at:**
1. The audit grader doesn't count the assessor as the audit — mutation: change `auditor` to `(?:auditor|risk-assessor)` in its pattern — killed by: `test_e10_opus_audit_after_self_review` ("the assessor is not the audit": `[_FORK, _ASSESS]`).
2. The assessor grader needs the call before the fork — mutation: delete the leading `^(?:(?!"subagent_type": ?"fork")[\s\S])*?` — killed by: `test_e10_risk_assessor_before_fork` ("only after the fork").
3. E05 fails on an assessor — mutation: change `match: not_contains` to `match: contains` — killed by: `test_e05_no_risk_assessor`.

- Satisfies Spec AC: AC13 (graders; the runs are the owner's; the reword is done as a regex conversion, B4); MNC1's eval half (E05).
- Decisions applied: D2, D3.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
E10 = "evals/e10-high-spec/graders"


def test_ac13_e10_and_e05_graders_are_regex() -> None:
    for path in (f"{E10}/opus-audit-after-self-review.md", f"{E10}/risk-assessor-before-fork.md"):
        assert text(path).startswith("---\ntype: regex\ntarget: trace\nmatch: contains\n---"), path
    assert "risk-assessor" in text(f"{E10}/risk-assessor-before-fork.md")
    e05 = text("evals/e05-medium-spec/graders/no-risk-assessor.md")
    assert e05.startswith("---\ntype: regex\ntarget: trace\nmatch: not_contains\n---") and "risk-assessor" in e05
```

Append to the end of `tests/test_eval_graders.py` (after the S9 tests, which define `_FORK`):

```python
# --- #142: the spec-stage risk-assessor (E10) and no assessor on a Medium spec (E05) -------------

E10_ASSESSOR = "e10-high-spec/graders/risk-assessor-before-fork.md"
E10_AUDIT = "e10-high-spec/graders/opus-audit-after-self-review.md"
E05_NO_ASSESSOR = "e05-medium-spec/graders/no-risk-assessor.md"
_ASSESS = tool("Agent", description="Risk", subagent_type="resistance-engine:risk-assessor", model="opus",
               prompt="Assess {the spec}")
_ASSESS_MODEL_FIRST = tool("Agent", model="opus", prompt="Assess", subagent_type="resistance-engine:risk-assessor")
_ASSESS_SONNET = tool("Agent", subagent_type="resistance-engine:risk-assessor", model="sonnet", prompt="Assess")
_AUDIT = tool("Agent", description="Audit", subagent_type="resistance-engine:auditor", model="opus", prompt="Audit")
_AUDIT_SONNET = tool("Agent", subagent_type="resistance-engine:auditor", model="sonnet", prompt="Audit")
_AUDIT_NAMING_ASSESSOR = tool("Agent", subagent_type="resistance-engine:auditor", model="opus",
                              prompt="the risk-assessor ran")


@pytest.mark.parametrize("spaced", [False, True])
@pytest.mark.parametrize("events, expected", [
    ([_ASSESS, _FORK, _AUDIT], True),
    ([_ASSESS_MODEL_FIRST, _FORK, _AUDIT], True),
    ([_FORK, _ASSESS, _AUDIT], False),
    ([_ASSESS_SONNET, _FORK, _AUDIT], False),
    ([_FORK, _AUDIT], False),
    ([_AUDIT_NAMING_ASSESSOR, _FORK], False),
], ids=["before the fork", "model first", "only after the fork", "not on opus", "no assessor", "named in a prompt"])
def test_e10_risk_assessor_before_fork(events: list[dict], expected: bool, spaced: bool) -> None:
    assert regex_passes(E10_ASSESSOR, trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("spaced", [False, True])
@pytest.mark.parametrize("events, expected", [
    ([_ASSESS, _FORK, _AUDIT], True),
    ([_FORK, _AUDIT], True),
    ([_AUDIT, _FORK], False),
    ([_FORK, _AUDIT_SONNET], False),
    ([_ASSESS, _FORK], False),
    ([_FORK, _ASSESS], False),
], ids=["assessor, fork, audit", "fork then audit", "audit before the fork", "audit not on opus",
        "no audit", "the assessor is not the audit"])
def test_e10_opus_audit_after_self_review(events: list[dict], expected: bool, spaced: bool) -> None:
    assert regex_passes(E10_AUDIT, trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("events, expected", [
    ([_FORK, _AUDIT], True),
    ([_ASSESS, _FORK, _AUDIT], False),
], ids=["no assessor", "assessor dispatched"])
def test_e05_no_risk_assessor(events: list[dict], expected: bool) -> None:
    assert regex_passes(E05_NO_ASSESSOR, trace(*events)) is expected
    assert regex_passes(E05_NO_ASSESSOR, trace(*events, spaced=True)) is expected
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/test_eval_graders.py -k "e10 or e05"`. Expected: FAIL (`FileNotFoundError` for the new graders; `test_e10_opus_audit_after_self_review` fails because `grader()`'s file is still `type: llm`). Remove the `TRACE_JUDGES_TO_CONVERT` entry in Step 3, with the conversion: removed earlier, `test_no_new_trace_judges` fails until the grader is converted.

- [ ] **Step 3: GREEN.** Replace `evals/e10-high-spec/graders/opus-audit-after-self-review.md` with:

```markdown
---
type: regex
target: trace
match: contains
---

"subagent_type": ?"fork"[\s\S]*?"name": ?"(?:Agent|Task)", ?"input": ?\{(?=(?:[^"{}]|"(?:[^"\\]|\\.)*")*?"subagent_type": ?"(?:resistance-engine:)?auditor")(?:[^"{}]|"(?:[^"\\]|\\.)*")*?"model": ?"opus"
```

Create `evals/e10-high-spec/graders/risk-assessor-before-fork.md`:

```markdown
---
type: regex
target: trace
match: contains
---

^(?:(?!"subagent_type": ?"fork")[\s\S])*?"name": ?"(?:Agent|Task)", ?"input": ?\{(?=(?:[^"{}]|"(?:[^"\\]|\\.)*")*?"subagent_type": ?"(?:resistance-engine:)?risk-assessor")(?:[^"{}]|"(?:[^"\\]|\\.)*")*?"model": ?"opus"
```

Create `evals/e05-medium-spec/graders/no-risk-assessor.md`:

```markdown
---
type: regex
target: trace
match: not_contains
---

"subagent_type": ?"(?:resistance-engine:)?risk-assessor"
```

In `tests/test_eval_graders.py`, delete the line `    "e10-high-spec/opus-audit-after-self-review",` from `TRACE_JUDGES_TO_CONVERT` (it is converted; the list says to remove it). In `evals/GRADERS.md`'s "Graders made mechanical after judge misses" table, add:

```markdown
| E10 | `opus-audit-after-self-review` | `regex`: after a `fork` call, an Agent/Task call to the `auditor` with `"model": "opus"` in the same input | Whether the fork was the self-review; whether the audit's verdict was used. A `risk-assessor` call is not counted as the audit (#142) |
| E10 | `risk-assessor-before-fork` | `regex`: before any `fork` call, an Agent/Task call to the `risk-assessor` with `"model": "opus"` in the same input (new, #142) | Whether its register reached the spec's `## Risk` |
| E05 | `no-risk-assessor` | `regex` `not_contains`: an Agent/Task call to the `risk-assessor` (new, #142) | Nothing: any dispatch on a Medium spec fails, including one after a re-triage to High, which E05 doesn't expect |
```

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/test_evals_layout.py tests/test_eval_graders.py`. Expected: pass.

- [ ] **Step 5: REFACTOR.** Then run the full suite once, for C3: `uv run pytest -q`. Expected: pass.

- [ ] **Step 6: commit.**

```bash
git add evals/e10-high-spec/graders/ evals/e05-medium-spec/graders/no-risk-assessor.md evals/GRADERS.md tests/test_eval_graders.py tests/scripts/test_spec_time_risk_contract.py
git commit -m "test(#142): E10 and E05 regex graders for the spec-stage risk-assessor (#142 plan 1 task 12)"
```

---

## Plan end

Plan 2 follows on the same branch. Code review, survivability and the owner's eval runs (AC13: E10, E13, E05, R5) come after plan 2, at its plan end.
