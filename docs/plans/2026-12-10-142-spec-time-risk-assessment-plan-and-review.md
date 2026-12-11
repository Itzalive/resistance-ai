# Spec-time risk assessment, plan 2: the plan stage and code review (#142, #79)

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** plan-time assessment builds on the spec's register (`writing-plans` step 9 and the plan reviewer prompt), and the code reviewer gets the Closed risks carried from the spec and plan (`reviewing-code`'s `{CLOSED_RISKS}`) (#142, #79).

**Architecture:** No architecture model. Markdown skill text, pinned in `tests/scripts/test_spec_time_risk_contract.py` (plan 1). There is one new reference, `skills/writing-plans/references/spec-register.md`, linked from step 9. `writing-plans/SKILL.md` is 19,995 bytes, so one aside nothing pins is cut and one rule moves to `references/testing.md` (B5). Depends on plan 1 (`docs/plans/2026-12-10-142-spec-time-risk-assessment.md`): its `closed.md` and the agent's plan mode.

**Alignment:** [APPROVED - READY FOR EXECUTION] (Opus auditor, round 2, 2026-12-11)

**Tech Stack:** Markdown, pytest.

**Spec:** `docs/specs/2026-12-10-142-spec-time-risk-assessment.md` — decisions applied: D4, D12, D15, D16 (the code reviewer compares the Closed rows with the spec's and plan's first approval; the plan's alignment marker) and D17 (each must-not-change row names its entry point), which the spec took in by amendment from this plan's N2 and N4. Must not change: MNC4, MNC5, MNC6 and MNC9, written in plan 1's Task 1, run in every task here.

**Open decisions:** none — assumptions: B5–B8 in `## Assumptions`.

**Size:** 4 tasks, 2 entry paths (the plan stage, through `writing-plans` step 9; code review, through `reviewing-code`), about 250 lines including test code (reported, not a target).

**Trust boundary:** unchanged.

**Risk:** High (spec R3, R10, R11, R12; N1–N4, Q3; `RISK.md` "Risk gates": Task 3 edits `skills/assessing-risk/SKILL.md`'s Code review row) — lenses: test-integrity, correctness.

**Existing tests:** if an existing test fails at any step, stop and report a plan hole (`executing-plans`). Never edit an existing test to make it pass, and never add to any allow-list. This plan edits no existing test file.

**Dry run:** the plan writer applied all four tasks, after plan 1, in a scratch worktree before review; results are in `## Dry run` at the end.

### Risk & Confidence Assessment

**Confidence:** 88%. Every edit is written out. The unknown is how a code reviewer applies a judgment-based reopen check, which only a real review shows.

**Complexity Risk:** Medium. Three skills read the same carried rows: step 9 writes them, the plan reviewer accepts them, and the code reviewer re-checks them. Each points to `closed.md` rather than restating it.

**Environmental Risk:** Low. Text and pytest only.

**Main failure modes:** register N1 (a reopened risk not escalated), N2 (the reviewer trusts a hand-copied list), N3 (a carried row passes with no owner decision), spec R11 (the reviewer misses a route-around).

---

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| B5 | To stay at or under 20,000 bytes, `writing-plans/SKILL.md` loses "Decisions settled only in chat get lost; …" (line 62, a reason, not a rule), and "Docstrings and comments the plan writes describe the code in the present tense, not the change history." (line 211) moves to the end of `references/testing.md` § 2, since it is the only statement of that rule | Medium | `grep -rnF` over `tests`, `evals`, `skills` and `docs/design` finds neither sentence elsewhere; `grep -rni "present tense" skills agents` finds only line 211 | Restore line 62 and move other step 9 detail into `spec-register.md` |
| B6 | The session running `reviewing-code` copies the Closed rows into `{CLOSED_RISKS}` with the spec's and plan's paths. The reviewer compares the copy with those files at their first approval (D16), so a row the session added, changed or left out is caught (N2) | Low | `reviewing-code/SKILL.md:70-79`: the session fills every placeholder; Task 3's cross-check sentence | A script that extracts the rows (out of scope: the owner chose no script in D15) |
| B7 | The code reviewer diffs against `{HEAD_SHA}`, not `HEAD` as spec AC3 and AC14 write it: the reviewed commit, which in the reviewer's checkout may not be `HEAD` (N7). `closed.md` keeps `HEAD` for spec and plan time, where the writer's checkout is the commit | Low | `reviewing-code/SKILL.md:76`: `{HEAD_SHA}` is the ending commit the reviewer is given | Use `HEAD` and say the reviewer checks out `{HEAD_SHA}` first |
| B8 | A spec row the plan's assessor re-scores gets a new id (`spec-register.md`), so the plan reviewer never reads it as carried | Low | Spec AC9: a carried High row is accepted only with the decision it cites; a changed row has none | Keep the id and mark the row "re-scored" |

## Caller and test sweep

| Changed | Callers and tests | Moves in |
|---|---|---|
| `writing-plans` step 9 | `test_reviewer_models_contract.py:130-145` (one numbered item; "dispatch the `resistance-engine:risk-assessor` agent", "`opus` for Medium", "reviewer_models", ".claude/resistance-engine.json"); `test_assessing_risk_contract.py:99-100` ("assess the written plan's risk before any review"); plan 1's MNC4 and MNC6. All kept | Task 1 |
| `plan-document-reviewer-prompt.md` hard gate 1 | `test_assessing_risk_contract.py:101` ("## Risk register"); plan 1's MNC5 sentence. Both kept | Task 2 |
| `reviewing-code/SKILL.md` placeholders and step 4 | Filled by the session running `reviewing-code` (`grep -rn "TRIAGED_RISK" skills` finds only this skill); `executing-plans` loads `reviewing-code` and fills nothing itself | Task 3 |
| `reviewing-code/code-reviewer.md` Risk section | `tests/test_review_contexts.py:50-51` (the agent's model; "`model: opus`" in SKILL.md); plan 1's MNC9 (the escalation header, kept, and now also used for a reopened risk). Kept | Task 3 |
| `assessing-risk/SKILL.md` "Where this runs" Code review row | Named, not quoted, by `reviewing-code` (`grep -rn "Where this runs" skills`); moved here from plan 1 so it is true when it lands | Task 3 |
| `writing-plans/references/testing.md` § 2 and § 4 | Loaded by `writing-plans`; no test quotes § 2's or § 4's paragraphs (`grep -rn "A REFACTOR step in every task\|Must-not-change tests come first" tests`) | Task 1 |
| `writing-plans/references/alignment.md` "Decision logic" | `test_review_log_cli.py:114` uses the verdict string only; no test quotes the list | Task 4 |

Commands: `grep -rn "TRIAGED_RISK\|code-reviewer.md" skills agents`, `grep -rn "risk-assessor" skills/writing-plans tests`.

## Risk register

Risk: High (spec R3, R10, R11, R12; N1–N4, Q3). Lenses: test-integrity, correctness. The spec's register (R1–R12) applies as approved. This plan changes the controls of R3 (step 9's report of changed or dropped rows), R10 (the plan writer's mutant for a new closure) and R11 (the code reviewer's reopen check); the others it doesn't touch. The rows below are what this plan adds, from the plan risk assessor (2026-12-10); its High rows were put to the owner, who decided N2 and N4 and applied the spec for N1 and N3.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| N1 | A carried Closed risk fails the reopen check at code review but isn't escalated: on a High-triaged item the class doesn't rise, so no escalation fires and the merge goes ahead | correctness, test-integrity | 3 × 2 = 6 | High (impact 3) | Task 3: a reopened carried risk is reported under the **Risk escalation** heading, which stops the merge (spec §1 point 3, D15). `test_ac14_code_reviewer_runs_the_reopen_check` pins it |
| N2 | `{CLOSED_RISKS}` is hand-copied by the session that wrote the code; a row that was never recorded reads as carried, and a recorded row left out is never checked | test-integrity | 3 × 2 = 6 | High (impact 3) | Spec D16 (amendment): the placeholder carries the spec's and plan's paths; the reviewer takes each row's fields from the files at their first approval, found from git history, and lists rows added since for the owner (Tasks 3 and 4). Residual: spec R12 |
| N3 | The plan reviewer accepts a carried High row whose spec decision-log entry doesn't exist, or a re-scored spec row that kept its `R` id | correctness | 3 × 2 = 6 | High (impact 3) | Spec AC9's condition, applied: accepted only when the spec's decision log holds the decision it cites; a re-scored row gets a new id (Tasks 1 and 2) |
| N4 | The reopen check reads the call path "from the entry point", but the copied row doesn't name it, so the reviewer guesses and a narrow guess misses a route-around (feeds R11) | test-integrity | 3 × 2 = 6 | High (impact 3) | Spec D17 (amendment): the must-not-change row names its entry point (plan 1 Task 2, `closed.md`), and `{CLOSED_RISKS}` copies it (Task 3) |
| Q3 | The code reviewer treats a passing reopen check as permission for a new closure | test-integrity | 3 × 2 = 6 | High (impact 3) | Decided by spec D12 and D15 (no new closures at diff time). Task 3: "Don't accept a new closure by an existing control"; N2's cross-check makes a new row visible as new |
| N5 | Cutting line 211 deletes the only statement of the present-tense docstring rule | correctness | 2 × 1 = 2 | Low | B5: it moves to `references/testing.md` § 2; `test_docstring_rule_moves_to_testing_md` |
| Q1 | `writing-plans/SKILL.md` goes over 20,000 bytes | correctness | 2 × 1 = 2 | Low | Measured in the dry run; `test_writing_plans_fits_compaction` |
| N7 | The reopen check diffs against `HEAD`, which in the reviewer's checkout may not be the reviewed commit | correctness | 1 × 2 = 2 | Low | Task 3's text diffs against `{HEAD_SHA}` |
| R12 | (carried from the spec) A history rewrite, or a session-written Medium marker, moves the baseline | test-integrity | as approved | High | As approved: accepted residual (spec D16) |

Not carried as rows: Q2 (Low, folded into N3's new-id rule) and N6 (the register line naming the wrong row, fixed in this plan's text).

**Unknown variables:** how a code reviewer applies the judgement-based reopen check and the baseline comparison in a real review (only a real review shows it; the plan end's code review on this branch is the first); whether `git log -G` finds the baseline on a squash-merged repository (D16 accepts that it may not; the reviewer then lists every row).

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 4 | 1–4 | Task 1 items 1–4; Task 2 item 1; Task 3 items 1–6 (strong, `RISK.md`); Task 4 item 1. Full suite: `uv run pytest -q` |

---

### Task 1: Step 9 builds on the spec's register

**Tier:** standard — complete text below; the judgement is the byte budget. Atomic: the docstring rule leaves SKILL.md for bytes and must land in `testing.md` in the same commit (N5).

**Files:**
- Modify: `skills/writing-plans/SKILL.md:29` (step 9), `:62` (cut) and `:211` (moved, B5); `skills/writing-plans/references/testing.md` (end of § 2; § 4's first paragraph)
- Create: `skills/writing-plans/references/spec-register.md`
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none (the pinned phrases stay; see the sweep).

**Reviewer looks at:**
1. The register is passed whatever the spec's class — mutation: change "the spec's risk register when it has one" to "the spec's risk register for a High spec" — killed by: `test_ac8_step_9_passes_the_register`.
2. A new closure by an existing control needs the plan writer's mutant — mutation: delete "needs your own mutant" from `spec-register.md` — killed by: `test_ac8_spec_register_reference`.
3. A carried High row needs a decision the spec actually holds — mutation: change "is decided when the spec's decision log holds the owner decision it cites" to "is decided by the spec's decision log" — killed by: `test_ac8_spec_register_reference`.
4. The plan's own must-not-change rows get a home and a test — mutation: delete the `## Must not change` sentence from `spec-register.md`, or the sentence from `testing.md` § 4 — killed by: `test_ac8_spec_register_reference`, `test_ac8_testing_md_runs_the_plans_own_mnc_rows`.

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
    assert "A carried High row is decided when the spec's decision log holds the owner decision it cites." in s
    assert "is scored again under a new id" in s
    assert "needs your own mutant, with its output in the plan, and a must-not-change row in the plan" in s
    assert "A risk the spec already closed is carried by reference" in s
    assert "A must-not-change row the plan adds goes in a `## Must not change` section after the header, or after `## Assumptions` when there is one, numbered on from the spec's last `MNC` id." in s


def test_ac8_testing_md_runs_the_plans_own_mnc_rows() -> None:
    assert "The same task writes a test for each must-not-change row in the plan's own `## Must not change` section, after the spec's." in flat(section("skills/writing-plans/references/testing.md", "## 4. Must-not-change tests come first, and pass"))


def test_docstring_rule_moves_to_testing_md() -> None:
    """N5: the rule cut from SKILL.md for bytes survives in references/testing.md."""
    assert "Docstrings and comments the plan writes describe the code in the present tense, not the change history." in flat(text("skills/writing-plans/references/testing.md"))


def test_writing_plans_fits_compaction() -> None:
    """Q1: compaction keeps about the first 20,000 bytes of a skill."""
    assert len((REPO / PLANS).read_bytes()) <= 20_000
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k "ac8 or writing_plans_fits or docstring_rule"`. Expected: FAIL in the three `ac8` tests (the reference one with `FileNotFoundError`); `docstring_rule` fails; `fits_compaction` passes (19,995 bytes).

- [ ] **Step 3: GREEN.** Step 9 becomes (one numbered item, one line):

```markdown
9. For Medium and High, assess the written plan's risk before any review: dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus` for Medium and High, or `reviewer_models` in `.claude/resistance-engine.json` per class) with the plan's path, the spec's path or "none", the spec's risk register when it has one, the triage line and the repository path; [references/spec-register.md](references/spec-register.md) says how its rows carry. Put its register under `## Risk register`, set **Risk**, and apply its Medium and Low mitigations. If the class is higher than triage recorded, stop for the owner on the High risks before review. A Low plan's **Risk** line is the triage class.
```

Delete line 62, "Decisions settled only in chat get lost; each found late costs a plan rewrite and a review round.", and the blank line after it. Delete line 211, "Docstrings and comments the plan writes describe the code in the present tense, not the change history.", and the blank line before it, and add that sentence as its own paragraph at the end of `references/testing.md` § 2 ("A REFACTOR step in every task"), after the paragraph that ends "because passing is when it is safe to do.". In `references/testing.md` § 4, append to the first paragraph, after "don't apply to it.":

```markdown
The same task writes a test for each must-not-change row in the plan's own `## Must not change` section, after the spec's.
```

Create `skills/writing-plans/references/spec-register.md`:

```markdown
# Building on the spec's risk register

Loaded at step 9 when the spec has a risk register: `## Risk`'s table, with `R` ids. Every High spec has one, and so does any spec that counts a risk Closed by a control already in the code. With no spec, or a spec with no register, the assessor does a full assessment, as before.

- Give the assessor the spec's register with the plan. It reports only the risks the register lacks, plus spec rows whose control, test or call path from the entry point the plan changes or drops (`resistance-engine:assessing-risk`, closed risks).
- The plan's `## Risk register` carries the spec's rows by id, with the class and mitigation as approved, then the assessor's new rows. A carried High row is decided when the spec's decision log holds the owner decision it cites. A new High row stops for the owner (step 9), and needs a recorded owner decision before the alignment check passes.
- A spec row the assessor reports as changed or dropped is scored again under a new id, so it isn't read as carried. A Closed row it reopens re-triages the work.
- A risk the plan newly counts Closed by a control already in the code needs your own mutant, with its output in the plan, and a must-not-change row in the plan (`resistance-engine:assessing-risk`, closed risks). A must-not-change row the plan adds goes in a `## Must not change` section after the header, or after `## Assumptions` when there is one, numbered on from the spec's last `MNC` id. A risk the spec already closed is carried by reference: its must-not-change test runs first, like every other.
```

- [ ] **Step 4: run GREEN and the callers' tests.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_reviewer_models_contract.py tests/scripts/test_assessing_risk_contract.py tests/scripts/test_writing_plans_contract.py && python3 skills/writing-skills/scripts/check-skill.py skills/writing-plans && wc -c skills/writing-plans/SKILL.md`. Expected: pass; `ok` with no size warning; 19,917 bytes.

- [ ] **Step 5: REFACTOR.** If over 20,000 bytes, stop: the edits differ from the plan. Never shorten a pinned phrase.

- [ ] **Step 6: commit.**

```bash
git add skills/writing-plans/SKILL.md skills/writing-plans/references/spec-register.md skills/writing-plans/references/testing.md tests/scripts/test_spec_time_risk_contract.py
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
1. A carried row needs a decision the spec holds — mutation: delete "only when the spec's decision log holds the owner decision each carried High row cites;" — killed by: `test_ac9_reviewer_accepts_carried_rows`.

- Satisfies Spec AC: AC9.
- Decisions applied: D4.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac9_reviewer_accepts_carried_rows() -> None:
    s = flat(text(PROMPT))
    assert "Reject if it is missing, or if a High risk in it has no owner decision recorded." in s
    assert "Spec rows carried by id count as recorded only when the spec's decision log holds the owner decision each carried High row cites; reject one that cites none, and a new High row with no decision of its own." in s
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac9`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In hard gate 1, after "      risk in it has no owner decision recorded.", add the lines (same indent):

```markdown
      Spec rows carried by id count as recorded only when the spec's decision log holds the
      owner decision each carried High row cites; reject one that cites none, and a new High
      row with no decision of its own.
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

**Tier:** strong — the reopen check is a judgment the reviewer applies at the last gate (spec R11, N1–N4, Q3), and the "Where this runs" row is on a `RISK.md` path. Atomic: the placeholder, the reviewer's check, step 4's escalation and the "Where this runs" row describe one behaviour and are only true together.

**Files:**
- Modify: `skills/reviewing-code/SKILL.md:79` (a `{CLOSED_RISKS}` placeholder after `{TRIAGED_RISK}`) and `:87` (step 4's escalation), `skills/reviewing-code/code-reviewer.md:40-53` (the Risk section), `skills/assessing-risk/SKILL.md:141` ("Where this runs", the Code review row)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none outside `reviewing-code` (the sweep). The plan's `**Alignment:**` marker the reviewer looks for is added by Task 4; until then the reviewer finds no plan baseline and lists every plan Closed row, which is the safe direction. The **Closed rows since approval** heading lives in the Risk section's instruction; the Output Format section isn't changed, as the **Risk escalation** heading isn't listed there either.

**Reviewer looks at:**
1. A route-around reopens the risk — mutation: delete "or that path" from the code-reviewer paragraph — killed by: `test_ac14_code_reviewer_runs_the_reopen_check`.
2. No new closures at review — mutation: delete "Don't accept a new closure by an existing control" — killed by: `test_ac14_code_reviewer_runs_the_reopen_check`.
3. A reopened risk stops the merge (N1) — mutation: delete "and report it under the **Risk escalation** heading below, which stops the merge" — killed by: `test_ac14_code_reviewer_runs_the_reopen_check`.
4. The copy is checked against the first approval, not the current files (N2, D16) — mutation: delete ", not from the copy" — killed by: `test_ac14_code_reviewer_runs_the_reopen_check`.
5. The session acting on the review stops for a same-class reopened risk (N1) — mutation: delete ", or a carried Closed risk reopened" from step 4 — killed by: `test_ac14_closed_risks_placeholder`.
6. A row added since approval stops the merge (D16) — mutation: delete ", or a row under the reviewer's **Closed rows since approval** heading" from step 4 — killed by: `test_ac14_closed_risks_placeholder`.

- Satisfies Spec AC: AC14; AC11 (the "Where this runs" Code review row, moved from plan 1).
- Decisions applied: D12 (diff stage), D15, D16 (the baseline), D17 (the entry point).
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED tests.**

```python
def test_ac14_closed_risks_placeholder() -> None:
    s = flat(text(REVIEW))
    assert "- A risk escalation (the diff is above its triaged class, or a carried Closed risk reopened), or a row under the reviewer's **Closed rows since approval** heading, stops the merge until the owner" in s
    assert "has seen it, or, for a listed row, confirmed it; for an escalation, the higher class's steps" in s
    assert "- `{CLOSED_RISKS}` - The spec's and plan's paths, then each risk their `## Risk` and `## Risk register` record as Closed by a control already in the code, copied with its must-not-change row, entry point and commit, values quoted as written (`resistance-engine:assessing-risk`, closed risks), or \"none\"" in s


def test_ac14_code_reviewer_runs_the_reopen_check() -> None:
    s = flat(section(REVIEWER, "## Risk"))
    assert "**Closed risks carried from the spec and plan:** {CLOSED_RISKS}" in s
    assert "First find each file's baseline from git history" in s
    assert "for the plan, the first commit that adds a line starting `**Alignment:** [APPROVED - READY FOR EXECUTION]`" in s
    assert "(`git log -G'^Triage:.*Risk: High' -- <spec>` finds nothing)" in s
    assert "take each row's test file, entry point and control lines from there, not from the copy" in s
    assert "under a **Closed rows since approval** heading in your review; it stops the merge until the owner confirms it" in s
    assert "With no baseline, or the file absent at it, list every Closed row from that file." in s
    assert "Don't judge sign-offs." in s
    assert "start from `git diff <commit> {HEAD_SHA} -- <test file> <control file>`, then read this diff's changes on the call path from the row's entry point to the control" in s
    assert "A touch to the test, its fixtures, the control's cited lines or that path, a touch you can't rule out, or an unreachable commit makes the risk open: score it in your register, and report it under the **Risk escalation** heading below, which stops the merge, whatever the class, naming the reopened row." in s
    assert "A carried risk that passes stays Closed and doesn't set the class." in s
    assert "Don't accept a new closure by an existing control: you can't make a mutant." in s


def test_ac11_where_this_runs_code_review_row() -> None:
    table = section(RISK, "## Where this runs")
    review = next(line for line in table.splitlines() if line.startswith("| Code review"))
    assert "Closed risks carried from the spec and plan" in review and "reopen check" in review
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k "ac14 or ac11_where_this_runs_code"`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In `skills/reviewing-code/SKILL.md`, after the `{TRIAGED_RISK}` placeholder line, add:

```markdown
- `{CLOSED_RISKS}` - The spec's and plan's paths, then each risk their `## Risk` and `## Risk register` record as Closed by a control already in the code, copied with its must-not-change row, entry point and commit, values quoted as written (`resistance-engine:assessing-risk`, closed risks), or "none"
```

In `skills/reviewing-code/code-reviewer.md`, after "**Triaged class:** {TRIAGED_RISK}", add a blank line and:

```markdown
**Closed risks carried from the spec and plan:** {CLOSED_RISKS}
```

After the paragraph that ends "Write the risk register, scored, in your review.", add:

```markdown
First find each file's baseline from git history: for the spec, the first commit that adds a status line starting `**Status:** `[SPEC-APPROVED]`` (`git log --reverse --format=%H -G'^\*\*Status:\*\* .\[SPEC-APPROVED\]' -- <spec>`, first result, where `.` stands for the backtick), or, for a spec never triaged High (`git log -G'^Triage:.*Risk: High' -- <spec>` finds nothing), one starting `**Status:** `APPROVED - INDEPENDENT AUDIT`` (`-G'^\*\*Status:\*\* .APPROVED - INDEPENDENT AUDIT'`); for the plan, the first commit that adds a line starting `**Alignment:** [APPROVED - READY FOR EXECUTION]` (`-G'^\*\*Alignment:\*\* \[APPROVED - READY FOR EXECUTION\]'`). Compare the Closed rows, and the must-not-change rows behind them, with the file at its baseline (`git show <baseline>:<path>`), and take each row's test file, entry point and control lines from there, not from the copy. List every Closed row or must-not-change row added or changed since the baseline under a **Closed rows since approval** heading in your review; it stops the merge until the owner confirms it. A baseline row missing from the copy is carried too. With no baseline, or the file absent at it, list every Closed row from that file. Don't judge sign-offs. For each carried Closed risk, run the reopen check in `assessing-risk`'s closed-risks file: start from `git diff <commit> {HEAD_SHA} -- <test file> <control file>`, then read this diff's changes on the call path from the row's entry point to the control. A touch to the test, its fixtures, the control's cited lines or that path, a touch you can't rule out, or an unreachable commit makes the risk open: score it in your register, and report it under the **Risk escalation** heading below, which stops the merge, whatever the class, naming the reopened row. A carried risk that passes stays Closed and doesn't set the class. Don't accept a new closure by an existing control: you can't make a mutant.
```

In `skills/reviewing-code/SKILL.md` step 4, replace the whole first bullet (its two lines, "- A risk escalation (the diff is above its triaged class) stops the merge until the owner" and "has seen it; the higher class's steps (spec, threat model, survivability) run first") with:

```markdown
- A risk escalation (the diff is above its triaged class, or a carried Closed risk reopened), or a row under the reviewer's **Closed rows since approval** heading, stops the merge until the owner
  has seen it, or, for a listed row, confirmed it; for an escalation, the higher class's steps (spec, threat model, survivability) run first
```

In `skills/assessing-risk/SKILL.md`, "Where this runs", replace the Code review row with:

```markdown
| Code review, on every change with or without a plan | The actual diff | All whose signals the diff shows; test integrity whenever a test file changed | The code reviewer, given the Closed risks carried from the spec and plan, which it compares with their first approval and puts through the reopen check |
```

- [ ] **Step 4: run GREEN and the callers' tests.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_assessing_risk_contract.py tests/test_review_contexts.py tests/test_eval_graders.py && python3 skills/writing-skills/scripts/check-skill.py skills/reviewing-code && python3 skills/writing-skills/scripts/check-skill.py skills/assessing-risk`. Expected: pass; `ok` for both.

- [ ] **Step 5: REFACTOR.** Read the Risk section top to bottom as the reviewer would: the escalation paragraph that follows must still read as the place a reopened risk is reported. Run `uv run pytest -q`. Expected: pass.

- [ ] **Step 6: commit.**

```bash
git add skills/reviewing-code/SKILL.md skills/reviewing-code/code-reviewer.md skills/assessing-risk/SKILL.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): code reviewer checks the carried Closed risks and escalates a reopened one (#142 plan 2 task 3)"
```

### Task 4: The approved plan carries its alignment marker

**Tier:** standard — one sentence, written out.

**Files:**
- Modify: `skills/writing-plans/references/alignment.md` (the "Decision logic" list)
- Test: `tests/scripts/test_spec_time_risk_contract.py`

**Callers that move with this task:** none. `plan-document-reviewer-prompt.md:199` keeps its status line; `test_review_log_cli.py:114` uses the verdict as a string and isn't affected.

**Reviewer looks at:**
1. The marker is a header line code review can find — mutation: change "add `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the plan's header" to "record the approval" — killed by: `test_ac15_alignment_marker`.

- Satisfies Spec AC: AC15 (the plan half; plan 1 Task 3 writes the spec half).
- Decisions applied: D16.
- **Test retention:** **Permanent**.

- [ ] **Step 1: write RED test.**

```python
ALIGNMENT = "skills/writing-plans/references/alignment.md"


def test_ac15_alignment_marker() -> None:
    s = flat(text(ALIGNMENT))
    assert "On `[APPROVED - READY FOR EXECUTION]`, add `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the plan's header, on a line of its own, in a commit after the approval." in s
    assert "Code review takes the first commit that adds that line as the plan's baseline for Closed risks (`resistance-engine:assessing-risk`, closed risks); don't add it before the approval or edit it later." in s
```

- [ ] **Step 2: run RED.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py -k ac15_alignment`. Expected: FAIL.

- [ ] **Step 3: GREEN.** In `skills/writing-plans/references/alignment.md`, after the `[REJECTED - SPEC INCOMPLETE]` bullet and before "Record the result", add a paragraph:

```markdown
On `[APPROVED - READY FOR EXECUTION]`, add `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the plan's header, on a line of its own, in a commit after the approval. Code review takes the first commit that adds that line as the plan's baseline for Closed risks (`resistance-engine:assessing-risk`, closed risks); don't add it before the approval or edit it later.
```

- [ ] **Step 4: run GREEN and the callers' tests.** Run: `uv run pytest -q tests/scripts/test_spec_time_risk_contract.py tests/scripts/test_writing_plans_contract.py tests/scripts/test_review_log_cli.py && python3 skills/writing-skills/scripts/check-skill.py skills/writing-plans`. Expected: pass; `ok`.

- [ ] **Step 5: REFACTOR.** Read "Decision logic" through "Record the result": the marker sentence must sit between the verdicts and the logging, not inside the verdict list.

- [ ] **Step 6: commit.**

```bash
git add skills/writing-plans/references/alignment.md tests/scripts/test_spec_time_risk_contract.py
git commit -m "feat(#142): an approved plan carries its alignment marker (#142 plan 2 task 4)"
```

---

## Dry run

Before review, the plan writer applied plan 1 and then this plan to a scratch worktree, by script, from the plans' own blocks, and deleted both afterwards; nothing from it is kept. On today's code the new tests all failed, and the must-not-change tests and `test_writing_plans_fits_compaction` passed. After both plans, with likec4 installed, the full `uv run pytest -q` passed (2,376 passed, 2 skipped: 2,146 in the first run, plus the 230 likec4 tests that passed on a re-run with likec4 copied in). `writing-plans/SKILL.md` measured 19,917 bytes and `reviewing-code/SKILL.md` 5,256; `check-skill.py --strict` was `ok` for `writing-plans`, `reviewing-code` and `assessing-risk`. Re-run on 2026-12-11 after the D16/D17 revision; each mutant in Task 1 item 4, Task 3 items 4 and 6 and Task 4 item 1 was killed.

## Plan end

After C1 the branch runs its plan end once, for both plans (`executing-plans`): the full suites, `reviewing-code` (Opus; the High class adds `security-review` only where the security lens is loaded, and it isn't), `survivability` with both lanes, then `ship`. Before merge, the owner runs evals E10 and E13 on the working tree, E05 and R5 for D6's evidence (AC13), and R4 (`r4-review-escalates`: Task 3 edits the code reviewer's Risk section and step 4, which R4's escalation exercises). The PR description lists them as merge conditions.
