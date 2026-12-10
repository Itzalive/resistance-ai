# Spec-time risk assessment, plan 2: the plan stage and code review (#142, #79)

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** plan-time assessment builds on the spec's register (`writing-plans` step 9 and the plan reviewer prompt), and the code reviewer gets the Closed risks carried from the spec and plan (`reviewing-code`'s `{CLOSED_RISKS}`) (#142, #79).

**Architecture:** No architecture model. Markdown skill text, pinned in `tests/scripts/test_spec_time_risk_contract.py` (plan 1). There is one new reference, `skills/writing-plans/references/spec-register.md`, linked from step 9. `writing-plans/SKILL.md` is 19,995 bytes, so two one-line asides nothing pins are cut to make room. Depends on plan 1 (`docs/plans/2026-12-10-142-spec-time-risk-assessment.md`): its `closed.md` and the agent's plan mode.

**Tech Stack:** Markdown, pytest.

**Spec:** `docs/specs/2026-12-10-142-spec-time-risk-assessment.md` — decisions applied: D4, D12, D15. Must not change: MNC4, MNC5, MNC6 and MNC9, written in plan 1's Task 1, run in every task here.

**Open decisions:** none — assumptions: B5–B6 in `## Assumptions`.

**Size:** 3 tasks, 2 entry paths (the plan stage, through `writing-plans` step 9; code review, through `reviewing-code`), about 250 lines including test code (reported, not a target).

**Trust boundary:** unchanged.

**Risk:** High (spec R3, R10, R11) — lenses: test-integrity, correctness.

### Risk & Confidence Assessment

**Confidence:** 88%. Every edit is written out. The unknown is how a code reviewer applies a judgment-based reopen check, which only a real review shows.

**Complexity Risk:** Medium. Three skills read the same carried rows: step 9 writes them, the plan reviewer accepts them, and the code reviewer re-checks them. Each points to `closed.md` rather than restating it.

**Environmental Risk:** Low. Text and pytest only.

**Main failure modes:** register Q1 (`writing-plans` over budget), Q2 (the plan reviewer rejects carried High rows), spec R11 (the reviewer misses a route-around).

---

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| B5 | Two asides in `writing-plans/SKILL.md` are cut to stay at or under 20,000 bytes: "Decisions settled only in chat get lost; …" (line 62) and "Docstrings and comments the plan writes …" (line 211). Nothing pins them, and the second is covered by `references/testing.md`'s present-tense rule | Medium | `grep -rnF "Decisions settled only in chat" tests` and `grep -rnF "Docstrings and comments the plan writes" tests` find nothing | Restore them and move other step 9 detail into `spec-register.md` |
| B6 | The code reviewer is filled from the spec's `## Risk` and the plan's `## Risk register` by the session running `reviewing-code`, which copies the Closed rows into `{CLOSED_RISKS}` | Low | `reviewing-code/SKILL.md:70-79`: the session fills every placeholder | A script that extracts the rows (out of scope: the owner chose no script in D15) |

## Caller and test sweep

| Changed | Callers and tests | Moves in |
|---|---|---|
| `writing-plans` step 9 | `test_reviewer_models_contract.py:130-145` (one numbered item; "dispatch the `resistance-engine:risk-assessor` agent", "`opus` for Medium", "reviewer_models", ".claude/resistance-engine.json"); `test_assessing_risk_contract.py:99-100` ("assess the written plan's risk before any review"); plan 1's MNC4 and MNC6. All kept | Task 1 |
| `plan-document-reviewer-prompt.md` hard gate 1 | `test_assessing_risk_contract.py:101` ("## Risk register"); plan 1's MNC5 sentence. Both kept | Task 2 |
| `reviewing-code/SKILL.md` placeholders | Filled by the session running `reviewing-code` (`grep -rn "TRIAGED_RISK" skills` finds only this skill); `executing-plans` loads `reviewing-code` and fills nothing itself | Task 3 |
| `reviewing-code/code-reviewer.md` Risk section | `tests/test_review_contexts.py:50-51` (the agent's model; "`model: opus`" in SKILL.md); plan 1's MNC9. Kept | Task 3 |

Commands: `grep -rn "TRIAGED_RISK\|code-reviewer.md" skills agents`, `grep -rn "risk-assessor" skills/writing-plans tests`.

## Risk register

Risk: High (spec R3, R10, R11; Q2). Lenses: test-integrity, correctness. The spec's register applies as approved; the rows below are what this plan adds.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| Q1 | `writing-plans/SKILL.md` goes over 20,000 bytes | correctness | 2 × 2 = 4 | Medium | B5's cuts; `test_writing_plans_fits_compaction` |
| Q2 | The plan reviewer still rejects a plan whose carried High row has no decision in the plan itself, sending every High plan back | correctness | 2 × 3 = 6 | Medium (impact 2 cap) | Task 2 says a carried row's decision is the spec's decision-log entry it cites; `test_ac9_reviewer_accepts_carried_rows` |
| Q3 | The code reviewer treats a passing reopen check as permission to accept a *new* closure | test-integrity | 3 × 1 = 3 | High (impact 3) | Task 3's text: "Don't accept a new closure by an existing control"; `test_ac14_code_reviewer_runs_the_reopen_check` |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–2; Task 2 item 1; Task 3 items 1–2 (strong). Full suite: `uv run pytest -q` |

---

### Task 1: Step 9 builds on the spec's register

**Tier:** standard — complete text below; the judgement is the byte budget.

**Files:**
- Modify: `skills/writing-plans/SKILL.md:29` (step 9), `:62` and `:211` (B5's cuts)
- Create: `skills/writing-plans/references/spec-register.md`
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none (the pinned phrases stay; see the sweep).

**Reviewer looks at:**
1. The register is passed whatever the spec's class — mutation: change "the spec's risk register when it has one" to "the spec's risk register for a High spec" — killed by: `test_ac8_step_9_passes_the_register`.
2. A new closure by an existing control needs the plan writer's mutant — mutation: delete "needs your own mutant" from `spec-register.md` — killed by: `test_ac8_spec_register_reference`.

- Satisfies Spec AC: AC8.
- Decisions applied: D4, D12.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
SPEC_REGISTER = "skills/writing-plans/references/spec-register.md"


def test_ac8_step_9_passes_the_register() -> None:
    s = flat(step(PLANS, 9))
    assert "dispatch the `resistance-engine:risk-assessor` agent" in s
    assert "`opus` for Medium" in s and "reviewer_models" in s and ".claude/resistance-engine.json" in s
    assert "assess the written plan's risk before any review" in s
    assert 'the spec\'s path or "none", the spec\'s risk register when it has one, the triage line and the repository path' in s
    assert "references/spec-register.md" in s


def test_ac8_spec_register_reference() -> None:
    s = flat(text(SPEC_REGISTER))
    assert "Every High spec has one, and so does any spec that counts a risk Closed by a control already in the code." in s
    assert "With no spec, or a spec with no register, the assessor does a full assessment, as before." in s
    assert "It reports only the risks the register lacks, plus spec rows whose control, test or call path from the entry point the plan changes or drops" in s
    assert "The plan's `## Risk register` carries the spec's rows by id, with the class and mitigation as approved, then the assessor's new rows." in s
    assert "needs your own mutant, with its output in the plan, and a must-not-change row in the plan" in s
    assert "A risk the spec already closed is carried by reference" in s


def test_writing_plans_fits_compaction() -> None:
    """Q1: compaction keeps about the first 20,000 bytes of a skill."""
    assert len((REPO / PLANS).read_bytes()) <= 20_000
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k "ac8 or writing_plans_fits"`. Expected: FAIL in both `ac8` tests; `fits_compaction` passes (19,995 bytes).

- [ ] **Step 3: GREEN.** Step 9 becomes (one numbered item, one line):

```markdown
9. For Medium and High, assess the written plan's risk before any review: dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus` for Medium and High, or `reviewer_models` in `.claude/resistance-engine.json` per class) with the plan's path, the spec's path or "none", the spec's risk register when it has one, the triage line and the repository path; [references/spec-register.md](references/spec-register.md) says how its rows carry. Put its register under `## Risk register`, set **Risk**, and apply its Medium and Low mitigations. If the class is higher than triage recorded, stop for the owner on the High risks before review. A Low plan's **Risk** line is the triage class.
```

Delete line 62, "Decisions settled only in chat get lost; each found late costs a plan rewrite and a review round.", and the blank line after it. Delete line 211, "Docstrings and comments the plan writes describe the code in the present tense, not the change history.", and the blank line before it.

Create `skills/writing-plans/references/spec-register.md`:

```markdown
# Building on the spec's risk register

Loaded at step 9 when the spec has a risk register: `## Risk`'s table, with `R` ids. Every High spec has one, and so does any spec that counts a risk Closed by a control already in the code. With no spec, or a spec with no register, the assessor does a full assessment, as before.

- Give the assessor the spec's register with the plan. It reports only the risks the register lacks, plus spec rows whose control, test or call path from the entry point the plan changes or drops (`resistance-engine:assessing-risk`, closed risks).
- The plan's `## Risk register` carries the spec's rows by id, with the class and mitigation as approved, then the assessor's new rows. A carried High row is decided by the spec's decision log. A new High row stops for the owner (step 9), and needs a recorded owner decision before the alignment check passes.
- A spec row the assessor reports as changed or dropped is scored again as a new row. A Closed row it reopens re-triages the work.
- A risk the plan newly counts Closed by a control already in the code needs your own mutant, with its output in the plan, and a must-not-change row in the plan (`resistance-engine:assessing-risk`, closed risks). A risk the spec already closed is carried by reference: its must-not-change test runs first, like every other.
```

- [ ] **Step 4: run GREEN and the callers' tests.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_reviewer_models_contract.py tests/scripts/test_assessing_risk_contract.py tests/scripts/test_writing_plans_contract.py && python3 skills/writing-skills/scripts/check-skill.py skills/writing-plans && wc -c skills/writing-plans/SKILL.md`. Expected: pass; `ok` with no size warning; at most 20,000 bytes.

- [ ] **Step 5: REFACTOR.** If over 20,000 bytes, shorten the clause before the link (never a pinned phrase) and rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/writing-plans/SKILL.md skills/writing-plans/references/spec-register.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): step 9 passes the spec's register; the plan carries its rows (#142 plan 2 task 1)"
```

---

### Task 2: The plan reviewer accepts carried rows

**Tier:** fast — one sentence, written out.

**Files:**
- Modify: `skills/writing-plans/plan-document-reviewer-prompt.md` (hard gate 1, after "has no owner decision recorded.")
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** `test_assessing_risk_contract.py:101` and plan 1's MNC5 (kept).

**Reviewer looks at:**
1. A new High row still needs its own decision — mutation: delete "a new High row needs its own" — killed by: `test_ac9_reviewer_accepts_carried_rows`.

- Satisfies Spec AC: AC9.
- Decisions applied: D4.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac9_reviewer_accepts_carried_rows() -> None:
    s = flat(text(PROMPT))
    assert "Reject if it is missing, or if a High risk in it has no owner decision recorded." in s
    assert "Spec rows carried by id count as recorded: a carried High row's owner decision is the spec's decision-log entry it cites; a new High row needs its own." in s
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac9`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In hard gate 1, after "      risk in it has no owner decision recorded.", add the lines (same indent):

```markdown
      Spec rows carried by id count as recorded: a carried High row's owner
      decision is the spec's decision-log entry it cites; a new High row needs its own.
```

- [ ] **Step 4: run GREEN.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_assessing_risk_contract.py tests/scripts/test_reviewer_models_contract.py`. Expected: pass.

- [ ] **Step 5: REFACTOR.** None expected; rerun Step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/writing-plans/plan-document-reviewer-prompt.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): plan reviewer accepts spec rows carried by id (#142 plan 2 task 2)"
```

---

### Task 3: The code reviewer gets the Closed risks

**Tier:** strong — the reopen check is a judgment the reviewer applies at the last gate (spec R11, Q3).

**Files:**
- Modify: `skills/reviewing-code/SKILL.md:79` (a `{CLOSED_RISKS}` placeholder after `{TRIAGED_RISK}`), `skills/reviewing-code/code-reviewer.md:40-53` (the Risk section)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none outside `reviewing-code` (the sweep).

**Reviewer looks at:**
1. A route-around reopens the risk — mutation: delete "or that path" from the code-reviewer paragraph — killed by: `test_ac14_code_reviewer_runs_the_reopen_check`.
2. No new closures at review — mutation: delete "Don't accept a new closure by an existing control" — killed by: `test_ac14_code_reviewer_runs_the_reopen_check`.

- Satisfies Spec AC: AC14.
- Decisions applied: D12 (diff stage), D15.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac14_closed_risks_placeholder() -> None:
    s = flat(text(REVIEW))
    assert "- `{CLOSED_RISKS}` - Each risk the spec's `## Risk` and the plan's `## Risk register` record as Closed by a control already in the code, copied with its must-not-change row and commit (`resistance-engine:assessing-risk`, closed risks), or \"none\"" in s


def test_ac14_code_reviewer_runs_the_reopen_check() -> None:
    s = flat(section(REVIEWER, "## Risk"))
    assert "**Closed risks carried from the spec and plan:** {CLOSED_RISKS}" in s
    assert "start from `git diff <commit> HEAD -- <test file> <control file>`, then read this diff's changes on the call path from the entry point to the control" in s
    assert "A touch to the test, its fixtures, the control's cited lines or that path, a touch you can't rule out, or an unreachable commit makes the risk open" in s
    assert "A carried risk that passes stays Closed and doesn't set the class." in s
    assert "Don't accept a new closure by an existing control: you can't make a mutant." in s
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac14`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In `skills/reviewing-code/SKILL.md`, after the `{TRIAGED_RISK}` placeholder line, add:

```markdown
- `{CLOSED_RISKS}` - Each risk the spec's `## Risk` and the plan's `## Risk register` record as Closed by a control already in the code, copied with its must-not-change row and commit (`resistance-engine:assessing-risk`, closed risks), or "none"
```

In `skills/reviewing-code/code-reviewer.md`, after "**Triaged class:** {TRIAGED_RISK}", add a blank line and:

```markdown
**Closed risks carried from the spec and plan:** {CLOSED_RISKS}
```

After the paragraph that ends "Write the risk register, scored, in your review.", add:

```markdown
For each carried Closed risk, run the reopen check in `assessing-risk`'s closed-risks file: start from `git diff <commit> HEAD -- <test file> <control file>`, then read this diff's changes on the call path from the entry point to the control. A touch to the test, its fixtures, the control's cited lines or that path, a touch you can't rule out, or an unreachable commit makes the risk open: score it in your register. A carried risk that passes stays Closed and doesn't set the class. Don't accept a new closure by an existing control: you can't make a mutant.
```

- [ ] **Step 4: run GREEN and the callers' tests.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/test_review_contexts.py tests/test_eval_graders.py && python3 skills/writing-skills/scripts/check-skill.py skills/reviewing-code`. Expected: pass; `ok`.

- [ ] **Step 5: REFACTOR.** Then run the full suite for C1: `uv run pytest -q`. Expected: pass.

- [ ] **Step 6: commit.**

```bash
git add skills/reviewing-code/SKILL.md skills/reviewing-code/code-reviewer.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): code reviewer gets the carried Closed risks and runs the reopen check (#142 plan 2 task 3)"
```

---

## Plan end

After C1 the branch runs its plan end once, for both plans (`executing-plans`): the full suites, `reviewing-code` (Opus; the High class adds `security-review` only where the security lens is loaded, and it isn't), `survivability` with both lanes, then `ship`. Before merge, the owner runs evals E10 and E13 on the working tree, and E05 and R5 for D6's evidence (AC13). The PR description lists them as merge conditions.
