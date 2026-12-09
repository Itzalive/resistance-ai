# Lenses grow only from repeats (#116) Implementation Plan

**Superseded, 2026-12-08:** #116 closed in favour of #132 (owner). Kept for its record: the rule, the lens-check evidence and the audit findings. Amendment D10–D12 was never approved, and none of this plan will be executed.

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A shipped lens gains a question only when the same kind of gap is found in two or more work items, single-item lens gaps are recorded where a retrospective across items reads them, and the lens check that started this is saved as evidence.

**Architecture:** No architecture model (`docs/architecture` holds no `.c4` model). The rule lives in `assessing-risk`'s Lenses section. Three writers record single-item gaps: `recording-runs`' friction table, `ship`'s steps 1b and 5, and `running-retrospectives`' steps 5 and 6. They write through one new script, `running-retrospectives/scripts/gaps.py`, into `docs/evidence/assessing-risk/gaps.md`. Contract tests pin the text; a script test pins the script.

**Tech Stack:** Markdown skills, Python 3 standard library, pytest (`uv run pytest`).

**Spec:** `docs/specs/2026-12-07-116-lenses-grow-from-repeats.md` (approved; amendment D6–D9 signed off 2026-12-08). Decisions applied: D1–D9.

**Open decisions:** none. The four the earlier audit left open were settled by the owner as amendment D6–D9 before this plan.

**Size:** 8 tasks, 2 entry paths (`ship`'s end of run, steps 1b and 5; `running-retrospectives`, from `ship` or run by the owner), 861 lines (reported, not a target).

**Trust boundary:** changed — see Trust-boundary table. Model-written text (a gap kind, a source) now reaches a stored Markdown table through `gaps.py`, and later retrospectives read it back.

**Risk:** High — lenses: correctness, privacy, test-integrity; assumptions: A1–A3 in the spec's section 2.

### Risk & Confidence Assessment

**Confidence:** 85% — every edit is written out and the script is small. Two things are untested here: whether a model follows the new text, and whether GitHub's merge honours `merge=union`.

**Complexity Risk:** Medium — driving variable: the same rule (what a lens gap is, and where a single-item gap is recorded) is stated in four skills and has to say the same thing in each.

**Environmental Risk:** Low — local files and the standard library only; no network, no new dependency. `merge=union` is a built-in git driver.

**Main failure modes:** the register entries are written by the risk assessor (`## Risk register`).

**Unknown variables:**
- Whether a model running `running-retrospectives` appends rows as step 5 says. The spec's AC2 checks the text only ("no eval covers it"), so this plan runs no behaviour eval. Logged as assumption P1.
- Whether GitHub's pull-request merge applies `merge=union` (spec R7: UNVERIFIED). `gaps.md` tells whoever resolves a conflict to keep both sides' rows (Task 3).

**Assumptions (this plan):**

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| P1 | Contract tests are the check for the skill text, without a RED/GREEN behaviour run (`writing-skills`' cycle), because the spec's AC2 says no eval covers it | Medium | Spec AC2, AC5 | add an eval case later; the text stays |
| P2 | `gaps.py` strips leading and trailing spaces from each field before writing, and checks emptiness after stripping | Low | Spec rule 9 ("a field is empty") | revert the strip |
| P3 | Where `gaps.md` doesn't end with a newline, `gaps.py` writes one before the row, so the file still gains exactly one row | Low | Spec AC7 ("exactly one row") | revert |
| P4 | The design doc gets one new §13 row (B33) and no other edit; §11's "never applies them" (line 599) stays, because the step-10 streams plan limits D8's design edits to §13 rows | Low | `docs/plans/2026-12-06-47-step10-streams.md:57` | edit §11 in a later item |

---

## Caller and test sweep

Searched `skills/`, `tests/`, `evals/`, `agents/`, `hooks/`, `docs/design/`, `README.md` and `AGENTS.md` with:

```bash
grep -rn "applies nothing\|beyond self-review\|never applies\|never apply\|rejection\`\|Skip it when\|nothing to analyse\|A review or audit rejected" --include=*.py --include=*.md --include=*.json --include=*.yaml --include=*.sh skills tests evals agents hooks docs/design README.md AGENTS.md
grep -rln "retrospective\|gaps.md\|friction" evals
grep -rn "running-retrospectives" tests/*.py tests/scripts/*.py
grep -rn "## Questions" skills/assessing-risk
```

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| `running-retrospectives`: "proposes and never applies" gains one exception | `tests/scripts/test_run_record_contract.py:60` `assert "never applies" in text.lower() ...` | assert | 5 | none: the phrase stays, so the assert still holds |
| same | `docs/design/skill-architecture.md:599` "and never applies them" | doc | — | none (P4) |
| `running-retrospectives` step 6's one-line report | `skills/running-retrospectives/SKILL.md:49` | skill text | 5 | Step 3 of Task 5 |
| `running-retrospectives` frontmatter `allowed-tools` | `tests/scripts/test_run_record_contract.py:56-62` reads the frontmatter for `scripts/gather.py` | assert | 5 | none: `gather.py` lines stay |
| `ship` step 5's "It applies nothing." and its skip rule | `skills/ship/SKILL.md:210-213` | skill text | 7 | Step 3 of Task 7 |
| `ship` step 5 | `tests/scripts/test_run_record_contract.py:43-47, 65-68, 83-85` (retrospective after Step 4, before `git worktree remove`, four "Retrospective (Step 5)") | assert | 7 | none: Step 4's four lines and the order stay |
| `recording-runs` `rejection` row | `skills/recording-runs/SKILL.md:190` | skill text | 6 | Step 3 of Task 6 |
| `ship` step 1b friction bullet | `skills/ship/SKILL.md:55-56`; `tests/scripts/test_run_record_contract.py:78-80` asserts "after its last run record" and "highest round" | assert | 6 | none: both phrases stay |
| new script `running-retrospectives/scripts/gaps.py` | `tests/test_skill_map.py:126-136` (old names may appear only in listed files) | assert | 4 | none: `gaps.py` holds no old name |
| new `assessing-risk` Lenses paragraphs | `tests/scripts/test_assessing_risk_contract.py:31-37` (`check-skill.py --strict`), `tests/test_check_skill_all.py` | assert | 2 | none: SKILL.md stays under 20,000 bytes (14,660 now) |
| `.gitattributes` | `*.c4 text eol=lf`, the only line | config | 3 | add `docs/evidence/assessing-risk/gaps.md merge=union` |
| evals | `evals/e12-run-record/graders/run-record-content.md` (no friction for a trivial run) | grader | — | none: no wording it checks changes |

No fake, mock or fixture holds any of these texts.

## Trust-boundary table

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| `gaps.py append` | `docs/evidence/assessing-risk/gaps.md`, one Markdown table row | `--kind`, `--item`, `--date`, `--source` | the retrospective's model (from review finding texts) | 4 | `tests/scripts/test_retrospective_gaps.py::test_a_field_that_would_break_the_table_is_refused`, `::test_an_empty_field_is_refused`, `::test_append_adds_one_row_and_changes_nothing_else` |
| `running-retrospectives` step 5 | reads `gaps.md` rows into its prompt to match gap kinds | stored rows | earlier retrospectives' model output, merged by review | 5 | `tests/scripts/test_run_record_contract.py::test_the_retrospective_records_and_proposes_lens_gaps` (it proposes only and the owner decides; the one write is `gaps.py append`) |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–2, Task 2 items 1–3, Task 3 items 1–2; focused tests |
| C2 | 5 | 4–5 | Task 4 items 1–4, Task 5 items 1–3; focused tests |
| C3 | 8 | 6–8 | Task 6 item 1, Task 7 items 1–3, Task 8 item 1; full suite (Tasks 5–7 change shared skills) |

---

### Task 1: Pin each shipped lens's question names

**Tier:** fast — complete code given.

**Files:**
- Test: `tests/scripts/test_assessing_risk_contract.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
1. A new question — mutation: add `- **Extra.** Anything?` under `## Questions` in `skills/assessing-risk/lenses/correctness.md` — killed by: `test_lens_questions_change_only_with_evidence[correctness]`.
2. The failure message asks for the evidence — mutation: rename `Boundaries.` to `Limits.` and read the failure — killed by: the same test, whose message names "two or more work items" and "owner's decision".

**Pinned by:** this task adds the pin (R3). It passes on today's files by design: it guards later edits, so its RED is the two mutations above, run in Step 2.

- Satisfies Spec AC: AC3, AC5 (lens names), R3
- Decisions applied: D1, D2, D3
- **Test retention:** Permanent

- [ ] **Step 1: add the pin.** In `tests/scripts/test_assessing_risk_contract.py`, add `import pytest` after `import sys`. Add, after the `LENSES` list:

```python
# Each shipped lens's question names, as `- **Name.**` bullets under `## Questions` (#116 R3).
LENS_QUESTIONS = {
    "security": ("Confidentiality.", "Integrity.", "Authentication and sessions.", "Least privilege.", "Secrets.",
                 "The insecure option."),
    "privacy": ("What data, and whose.", "Where it goes.", "Who sees it.", "How long.", "Consent and purpose."),
    "ai-and-model": ("Text the model sees.", "Trusting the output.", "Who receives the output.",
                     "Data sent to the provider.", "Tool permissions.", "Failure, cost and quota."),
    "data-integrity": ("Recording.", "Old data, new code.", "New data, old code.", "Migration.",
                       "Deletion and overwrite.", "Idempotency.", "Atomicity."),
    "external-contracts": ("Who depends on it.", "Compatible or breaking.", "What has gone out.", "Versioning."),
    "availability-and-cost": ("Bounds.", "Timeouts and retries.", "Failure.", "Rate limits and quotas.", "Spend."),
    "supply-chain": ("Does it exist.", "Pinned.", "What it can do.", "CI and build."),
    "deployment-and-operations": ("Rollout.", "Rollback.", "Flags.", "Visibility.", "Environments.",
                                  "Deferred actions."),
    "correctness": ("The requirement.", "Boundaries.", "Dates and times.", "Ordering.", "Concurrency.",
                    "State the code assumes."),
    "test-integrity": ("Changed expectations.", "Skipped, expected-to-fail or deleted tests.", "Special cases.",
                       "Mocks.", "Weakened assertions.", "Coverage of the change."),
    "agent-actions": ("Where it points.", "What it changes.", "Undo.", "Authority.", "Scope."),
}
GROWTH = (
    "A shipped lens gains or widens a question only when the same kind of gap is found in two or more work items, "
    "or after one item for an impact-3 gap with the owner's decision recorded (assessing-risk, Lenses; #116 D1, D3). "
    "Name both items, or the owner's decision, in the PR, then update LENS_QUESTIONS."
)
```

Add, at the end of the module:

```python
def test_every_shipped_lens_has_pinned_questions() -> None:
    assert sorted(LENS_QUESTIONS) == sorted(LENSES)


@pytest.mark.parametrize("lens", LENSES)
def test_lens_questions_change_only_with_evidence(lens: str) -> None:
    questions = _text(SKILL_DIR / "lenses" / f"{lens}.md").split("\n## Questions\n", 1)[1].split("\n## ", 1)[0]
    bullets = [line for line in questions.splitlines() if line.startswith("- ")]
    assert all(line.startswith("- **") for line in bullets), GROWTH
    assert tuple(re.findall(r"^- \*\*(.+?)\*\*", questions, re.M)) == LENS_QUESTIONS[lens], GROWTH
```

- [ ] **Step 2: prove it bites.** Run `uv run pytest -q tests/scripts/test_assessing_risk_contract.py -k lens_questions` — Expected: 11 passed. Then, in a scratch copy (`S=$(mktemp -d) && git archive HEAD | tar -x -C "$S" && cp -f tests/scripts/test_assessing_risk_contract.py "$S/tests/scripts/"`), apply each Reviewer-looks-at mutation, run `cd "$S" && uv run --project /home/user/resistance-ai pytest -q tests/scripts/test_assessing_risk_contract.py -k lens_questions`, and see 1 failed whose message contains `two or more work items`. Never mutate the checkout.

- [ ] **Step 3: run the module.** `uv run pytest -q tests/scripts/test_assessing_risk_contract.py` — Expected: PASS.

- [ ] **Step 4: REFACTOR** — none.

- [ ] **Step 5: commit**

```bash
git add tests/scripts/test_assessing_risk_contract.py
git commit -m "test(116): pin each shipped lens's question names (#47 step 10 D8)"
```

### Task 2: `assessing-risk` states how the shipped lenses grow and what a lens gap is

**Tier:** standard — a `RISK.md` High path (`skills/assessing-risk/**`); every edit is written out.

**Files:**
- Modify: `skills/assessing-risk/SKILL.md` (the Lenses section, after "A repo's `RISK.md` can add lenses of its own; load those the same way.")
- Test: `tests/scripts/test_assessing_risk_contract.py`

**Callers that move with this task:** `tests/scripts/test_assessing_risk_contract.py:31-37` (strict checker).

**Reviewer looks at:**
1. The two-item threshold — mutation: "two or more work items" → "one or more work items" — killed by: `test_lens_growth_rule_is_stated`.
2. What a lens gap excludes — mutation: drop "A finding of kind `wording` or `slip`, or one the register raised and the work then ignored, is not a lens gap" — killed by: `test_lens_gap_is_defined`.
3. Self-review counts (D9) — mutation: "counts like any other review's" → "doesn't count" — killed by: `test_lens_gap_is_defined`.

- Satisfies Spec AC: AC1, AC5 (AC1's elements)
- Decisions applied: D1, D3, D9
- **Test retention:** Permanent

- [ ] **Step 1: RED.** Add at the end of `tests/scripts/test_assessing_risk_contract.py`:

```python
def _lenses_section() -> str:
    return " ".join(_text(SKILL).split("\n## Lenses\n", 1)[1].split("\n## ", 1)[0].split())


def test_lens_growth_rule_is_stated() -> None:
    section = _lenses_section()
    for phrase in (
        "A shipped lens gains a question only when the same kind of gap has been found in two or more work items.",
        "A work item is a distinct issue or `item_id`: several runs of one item count once, and synthetic checks and "
        "eval runs don't count.",
        "Two gaps are the same kind when one general question, written in one line, would have raised both.",
        "Gaining a question means a new bullet under a lens's `## Questions`, a change that widens what a question "
        "asks, or a new lens; a wording fix that keeps a question's meaning doesn't count.",
        "Questions stay general: a kind of failure (\"can reference data be out of date?\"), not a domain case",
        "a gap whose harm can't be undone (impact 3) may be added after one item, with the owner's decision recorded "
        "in the issue or PR that adds it: the item, its impact-3 score and the owner's words.",
        "The rule covers the shipped lenses only; a repo's own `RISK.md` lenses are its own.",
    ):
        assert phrase in section, phrase


def test_lens_gap_is_defined() -> None:
    section = _lenses_section()
    for phrase in (
        "A **lens gap** is a finding, in a review or after one, that a question in a shipped lens would have raised "
        "before the stage where it was found, and that the item's risk register did not raise.",
        "A finding of kind `wording` or `slip`, or one the register raised and the work then ignored, is not a lens "
        "gap. A finding of the author's own self-review counts like any other review's.",
        "A lens gap seen in one item stays out of the lenses and is recorded where a retrospective across items reads "
        "it: `resistance-engine:running-retrospectives` says how.",
    ):
        assert phrase in section, phrase
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_assessing_risk_contract.py -k "growth or lens_gap"` — Expected: 2 failed.

- [ ] **Step 3: GREEN.** In `skills/assessing-risk/SKILL.md`, replace the line

`A repo's `RISK.md` can add lenses of its own; load those the same way.`

with (the first line kept, a blank line between paragraphs):

```markdown
A repo's `RISK.md` can add lenses of its own; load those the same way.

**How the shipped lenses grow.** A shipped lens gains a question only when the same kind of gap has been found in two or more work items. A work item is a distinct issue or `item_id`: several runs of one item count once, and synthetic checks and eval runs don't count. Two gaps are the same kind when one general question, written in one line, would have raised both. Gaining a question means a new bullet under a lens's `## Questions`, a change that widens what a question asks, or a new lens; a wording fix that keeps a question's meaning doesn't count. Questions stay general: a kind of failure ("can reference data be out of date?"), not a domain case ("the invoice date's time zone"). One exception: a gap whose harm can't be undone (impact 3) may be added after one item, with the owner's decision recorded in the issue or PR that adds it: the item, its impact-3 score and the owner's words. The rule covers the shipped lenses only; a repo's own `RISK.md` lenses are its own.

A **lens gap** is a finding, in a review or after one, that a question in a shipped lens would have raised before the stage where it was found, and that the item's risk register did not raise. A finding of kind `wording` or `slip`, or one the register raised and the work then ignored, is not a lens gap. A finding of the author's own self-review counts like any other review's. A lens gap seen in one item stays out of the lenses and is recorded where a retrospective across items reads it: `resistance-engine:running-retrospectives` says how.
```

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_assessing_risk_contract.py tests/test_check_skill_all.py tests/test_skill_map.py` and `python3 skills/writing-skills/scripts/check-skill.py --strict skills/assessing-risk` — Expected: PASS and `assessing-risk: ok`.

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add skills/assessing-risk/SKILL.md tests/scripts/test_assessing_risk_contract.py
git commit -m "feat(116): assessing-risk states how shipped lenses grow and defines a lens gap (#47 step 10 D8)"
```

### Task 3: The lens check's evidence, the seeded `gaps.md` and its union merge

**Tier:** fast — three files written out in full.

**Files:**
- Create: `docs/evidence/assessing-risk/2026-12-07-lens-check.md`
- Create: `docs/evidence/assessing-risk/gaps.md`
- Modify: `.gitattributes`
- Test: `tests/scripts/test_assessing_risk_contract.py`

**Callers that move with this task:** `.gitattributes` (sweep row).

**Reviewer looks at:**
1. The union merge line — mutation: drop `docs/evidence/assessing-risk/gaps.md merge=union` from `.gitattributes` — killed by: `test_gaps_table_is_seeded_and_merges_by_union`.
2. The seed rows' item — mutation: change one row's item to `#116` — killed by: `test_gaps_table_is_seeded_and_merges_by_union`.

- Satisfies Spec AC: AC4, AC5 (AC4's files, the `.gitattributes` line, the conflict line)
- Decisions applied: D2, D8; rule 7 (A3), rule 8
- **Test retention:** Permanent

- [ ] **Step 1: RED.** Add at the end of `tests/scripts/test_assessing_risk_contract.py`:

```python
EVIDENCE = Path("docs/evidence/assessing-risk")
GAPS_HEADER = "| kind | item | date | source |"


def test_lens_check_evidence_is_saved() -> None:
    text = _text(EVIDENCE / "2026-12-07-lens-check.md")
    assert "operator-editable config" in text and "It was not told what to look for." in text
    for row in (
        "| Input outside its valid range | R11, Q19",
        "| Stale or foreign reference data | R7, Q23–24",
        "| Side effect before a later item fails | R16, Q31",
        "| A \"nothing happened\" test with no positive control | R4",
    ):
        assert row in text, row
    for caveat in ("One run.", "knew the gaps", "summarised here, not quoted", "over-produced"):
        assert caveat in text, caveat


def test_gaps_table_is_seeded_and_merges_by_union() -> None:
    lines = _text(EVIDENCE / "gaps.md").splitlines()
    assert GAPS_HEADER in lines
    assert "On a merge conflict in this file, keep both sides' rows." in lines
    start = lines.index(GAPS_HEADER) + 2
    rows = [line.split(" | ") for line in lines[start:] if line.startswith("| ")]
    assert len(rows) == 4
    assert all(row[1] == "field comparison, 2026-12, #116" and row[2] == "2026-12-07" for row in rows)
    assert "docs/evidence/assessing-risk/gaps.md merge=union" in _text(".gitattributes").splitlines()
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_assessing_risk_contract.py -k "evidence or gaps_table"` — Expected: 2 failed (FileNotFoundError).

- [ ] **Step 3: GREEN.** `mkdir -p docs/evidence/assessing-risk`, then write `docs/evidence/assessing-risk/2026-12-07-lens-check.md`:

```markdown
# Lens check, 2026-12-07 (#116)

Whether today's shipped lenses raise the four gaps of the owner's field comparison (one bug-fix item built several
ways, 2026-12). It is the baseline for `assessing-risk`'s rule on how the shipped lenses grow (its Lenses section).

## Method

A fresh Opus agent, given only `skills/assessing-risk/SKILL.md` and the lens files, assessed a synthetic change
written for the check. It was not told what to look for.

The change, summarised: incoming values arrive in batches and are validated against a range set in an
operator-editable config; each item in a batch is checked in a loop, with a warning logged per item; the batch is
stored only if every item passes; a nightly job recomputes a derived figure from stored values and the config; two
integration tests wait a fixed time and assert that no derived record appears.

## Result

| The comparison's gap | Raised as | Lens |
|---|---|---|
| Input outside its valid range | R11, Q19 (a value above the configured range) | correctness, Boundaries |
| Stale or foreign reference data | R7, Q23–24 (config edited between batches; the nightly job applies today's value to history) | data-integrity; correctness, Assumed state |
| Side effect before a later item fails | R16, Q31 (warnings logged for items of a batch later rejected) | correctness |
| A "nothing happened" test with no positive control | R4 (integration tests pass even if the bad batch is stored) | test-integrity |

All four were raised, so no lens question changes (#116 D2). The four gap kinds are seeded in [gaps.md](gaps.md) as
one item's gaps.

## Caveats

- One run.
- The case was written by someone who knew the gaps, and it stated the config edits and the per-item logging, which
  made two gaps easier to see.
- The case is summarised here, not quoted.
- The lenses over-produced: 19 risks, 63 questions and class High for a bug fix. That goes to #79 as evidence.
```

Write `docs/evidence/assessing-risk/gaps.md`:

```markdown
# Lens gaps seen in one work item

A shipped lens gains a question only when the same kind of gap is found in two or more work items
(`skills/assessing-risk/SKILL.md`, Lenses). This table holds each lens gap seen so far, one row per gap and item.
`running-retrospectives` appends rows with `scripts/gaps.py append` and matches new gaps against them. A row's
`item` is the work item's `item_id`; the kind is one general question in one line.

On a merge conflict in this file, keep both sides' rows.

| kind | item | date | source |
|---|---|---|---|
| Can an input fall outside the range it is checked against? | field comparison, 2026-12, #116 | 2026-12-07 | owner's field comparison; the lens check raised it (correctness) |
| Can reference data be out of date, or come from another source? | field comparison, 2026-12, #116 | 2026-12-07 | owner's field comparison; the lens check raised it (data-integrity, correctness) |
| Can a side effect happen before a later step fails? | field comparison, 2026-12, #116 | 2026-12-07 | owner's field comparison; the lens check raised it (correctness) |
| Does a test that asserts nothing happened have a positive control? | field comparison, 2026-12, #116 | 2026-12-07 | owner's field comparison; the lens check raised it (test-integrity) |
```

Append to `.gitattributes` (after `*.c4 text eol=lf`):

```
docs/evidence/assessing-risk/gaps.md merge=union
```

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_assessing_risk_contract.py` and `git check-attr merge docs/evidence/assessing-risk/gaps.md` — Expected: PASS, and `docs/evidence/assessing-risk/gaps.md: merge: union`.

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add docs/evidence/assessing-risk .gitattributes tests/scripts/test_assessing_risk_contract.py
git commit -m "docs(116): save the lens check and seed gaps.md, merged by union (#47 step 10 D8)"
```

### Task 4: `gaps.py append` writes one row or nothing

**Tier:** standard — a new write path; full code given, but the refusals are the trust rule.

**Files:**
- Create: `skills/running-retrospectives/scripts/gaps.py`
- Test: `tests/scripts/test_retrospective_gaps.py`

**Callers that move with this task:** `tests/test_skill_map.py:126-136` (no edit; `gaps.py` holds no old name).

**Reviewer looks at:**
1. The `|` refusal — mutation: drop `"|"` from `FORBIDDEN` — killed by: `test_a_field_that_would_break_the_table_is_refused[...-|]`.
2. Emptiness after stripping — mutation: `if not value.strip()` → `if not value` — killed by: `test_an_empty_field_is_refused[...-  ]`.
3. Missing file writes nothing — mutation: create the file when missing (`args.file.touch()` before the check) — killed by: `test_a_missing_file_is_refused_and_not_created`.
4. Row on a new line — mutation: always write the row with no leading newline — killed by: `test_a_file_without_a_final_newline_still_gains_one_row`.

- Satisfies Spec AC: AC7 (the script)
- Decisions applied: D6; rule 9; P2, P3
- **Test retention:** Permanent

- [ ] **Step 1: RED.** Create `tests/scripts/test_retrospective_gaps.py`:

```python
"""running-retrospectives' gaps script (#116 rule 9, D6): one row in an existing gaps.md, or nothing."""
from __future__ import annotations

import subprocess
import sys
import uuid
from pathlib import Path

import pytest

GAPS = Path("skills/running-retrospectives/scripts/gaps.py").resolve()
TABLE = "# Lens gaps\n\n| kind | item | date | source |\n|---|---|---|---|\n"
FIELDS = ("kind", "item", "date", "source")


def repo(tmp_path: Path, text: str | None = TABLE) -> Path:
    path = tmp_path / "docs" / "evidence" / "assessing-risk" / "gaps.md"
    if text is not None:
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8", newline="")
    return path


def values(**changed: str) -> dict[str, str]:
    return {"kind": "Can a side effect happen before a later step fails?", "item": f"item-{uuid.uuid4().hex[:8]}",
            "date": "2026-12-08", "source": "code review, round 1", **changed}


def append(tmp_path: Path, fields: dict[str, str]) -> subprocess.CompletedProcess[str]:
    args = [arg for name in FIELDS for arg in (f"--{name}", fields[name])]
    return subprocess.run([sys.executable, str(GAPS), "append", *args], cwd=tmp_path, capture_output=True,
                          text=True, encoding="utf-8")


def test_append_adds_one_row_and_changes_nothing_else(tmp_path: Path) -> None:
    path, fields = repo(tmp_path), values()
    result = append(tmp_path, fields)
    assert result.returncode == 0, result.stderr
    row = f"| {fields['kind']} | {fields['item']} | 2026-12-08 | code review, round 1 |\n"
    assert path.read_text(encoding="utf-8") == TABLE + row


def test_two_appends_add_two_rows_in_order(tmp_path: Path) -> None:
    path, first, second = repo(tmp_path), values(), values()
    assert append(tmp_path, first).returncode == 0 and append(tmp_path, second).returncode == 0
    rows = path.read_text(encoding="utf-8")[len(TABLE):].splitlines()
    assert [row.split(" | ")[1] for row in rows] == [first["item"], second["item"]]


def test_fields_are_stripped(tmp_path: Path) -> None:
    path, fields = repo(tmp_path), values(source="  owner, after ship  ")
    assert append(tmp_path, fields).returncode == 0
    assert path.read_text(encoding="utf-8").endswith("| 2026-12-08 | owner, after ship |\n")


def test_a_file_without_a_final_newline_still_gains_one_row(tmp_path: Path) -> None:
    path, fields = repo(tmp_path, TABLE.rstrip("\n")), values()
    assert append(tmp_path, fields).returncode == 0
    assert path.read_text(encoding="utf-8").splitlines()[-2:] == [
        "|---|---|---|---|", f"| {fields['kind']} | {fields['item']} | 2026-12-08 | code review, round 1 |"]


def test_a_missing_file_is_refused_and_not_created(tmp_path: Path) -> None:
    path = repo(tmp_path, None)
    result = append(tmp_path, values())
    assert result.returncode == 2
    assert "no such file" in result.stderr and "skill feedback" in result.stderr
    assert not path.exists()


@pytest.mark.parametrize("name", FIELDS)
@pytest.mark.parametrize("bad", ["", "  "])
def test_an_empty_field_is_refused(tmp_path: Path, name: str, bad: str) -> None:
    path = repo(tmp_path)
    result = append(tmp_path, values(**{name: bad}))
    assert result.returncode == 2 and f"--{name} is empty" in result.stderr
    assert path.read_text(encoding="utf-8") == TABLE


@pytest.mark.parametrize("name", FIELDS)
@pytest.mark.parametrize("bad", ["|", "\n", "\r"])
def test_a_field_that_would_break_the_table_is_refused(tmp_path: Path, name: str, bad: str) -> None:
    path = repo(tmp_path)
    result = append(tmp_path, values(**{name: f"a{bad}b"}))
    assert result.returncode == 2 and f"--{name} holds" in result.stderr
    assert path.read_text(encoding="utf-8") == TABLE


def test_a_missing_argument_is_refused(tmp_path: Path) -> None:
    path = repo(tmp_path)
    result = subprocess.run([sys.executable, str(GAPS), "append", "--kind", "k"], cwd=tmp_path,
                            capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 2
    assert path.read_text(encoding="utf-8") == TABLE
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_retrospective_gaps.py` — Expected: FAIL (the script doesn't exist; every subprocess exits 2 with "No such file", so the success tests fail).

- [ ] **Step 3: GREEN.** Create `skills/running-retrospectives/scripts/gaps.py`:

```python
#!/usr/bin/env python3
"""Append one lens-gap row to docs/evidence/assessing-risk/gaps.md.

Usage: gaps.py append --kind KIND --item ITEM_ID --date DATE --source SOURCE [--file PATH]

Appends exactly one Markdown table row, `| kind | item | date | source |`, to an existing file and changes nothing
else. Each field is stripped of surrounding spaces. Writes nothing and exits 2 when the file is missing, a field is
empty, or a field holds `|`, a line feed or a carriage return. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

DEFAULT = Path("docs/evidence/assessing-risk/gaps.md")
FIELDS = ("kind", "item", "date", "source")
FORBIDDEN = {"|": "`|`", "\n": "a line feed", "\r": "a carriage return"}


def problems(values: dict[str, str]) -> list[str]:
    found = []
    for name in FIELDS:
        value = values[name]
        if not value.strip():
            found.append(f"--{name} is empty")
        found += [f"--{name} holds {label}" for char, label in FORBIDDEN.items() if char in value]
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Append one lens-gap row to gaps.md.")
    commands = parser.add_subparsers(dest="command", required=True)
    append = commands.add_parser("append", help="append one row")
    for name in FIELDS:
        append.add_argument(f"--{name}", required=True)
    append.add_argument("--file", type=Path, default=DEFAULT)
    args = parser.parse_args(argv)

    values = {name: getattr(args, name) for name in FIELDS}
    errors = problems(values)
    if not args.file.is_file():
        errors.insert(0, f"{args.file}: no such file. gaps.md exists only in the resistance-engine repository; "
                         "elsewhere, send the gap as skill feedback")
    if errors:
        for error in errors:
            print(f"gaps: {error}", file=sys.stderr)
        return 2

    text = args.file.read_text(encoding="utf-8")
    row = "| " + " | ".join(values[name].strip() for name in FIELDS) + " |\n"
    with args.file.open("a", encoding="utf-8", newline="") as out:
        out.write(("\n" if text and not text.endswith("\n") else "") + row)
    print(row, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_retrospective_gaps.py tests/test_skill_map.py` — Expected: PASS (26 tests in the new module).

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add skills/running-retrospectives/scripts/gaps.py tests/scripts/test_retrospective_gaps.py
git commit -m "feat(116): gaps.py appends one lens-gap row or refuses (#47 step 10 D8)"
```

### Task 5: `running-retrospectives` records single-item lens gaps and proposes only on repeats

**Tier:** standard — the skill's one write exception and its matching rule; every edit is written out.

**Files:**
- Modify: `skills/running-retrospectives/SKILL.md` (frontmatter `allowed-tools`; the "proposes and never applies" paragraph; step 5; step 6)
- Test: `tests/scripts/test_run_record_contract.py`

**Callers that move with this task:** `tests/scripts/test_run_record_contract.py:56-62` (no edit: "never applies" and `scripts/gather.py` stay).

**Reviewer looks at:**
1. The repeat threshold — mutation: "two or more work items" → "two or more runs" in step 5's lens paragraph — killed by: `test_the_retrospective_records_and_proposes_lens_gaps`.
2. The write grant — mutation: drop the `python3 ... gaps.py` line from `allowed-tools` — killed by: `test_the_retrospective_records_and_proposes_lens_gaps`.
3. Step 6 checks self-review texts — mutation: restore step 6's old sentence — killed by: `test_the_retrospective_records_and_proposes_lens_gaps`.

- Satisfies Spec AC: AC2, AC5 (AC2's elements), AC7 (`allowed-tools`)
- Decisions applied: D1, D4, D5, D7, D9; rules 2, 5, 9
- **Test retention:** Permanent

- [ ] **Step 1: RED.** Add after `test_the_retrospective_reads_through_its_script_and_applies_nothing` in `tests/scripts/test_run_record_contract.py`:

```python
def test_the_retrospective_records_and_proposes_lens_gaps() -> None:
    fields = frontmatter("running-retrospectives")
    assert 'Bash(python "${CLAUDE_SKILL_DIR}/scripts/gaps.py" append *)' in fields
    assert 'Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/gaps.py" append *)' in fields
    text = " ".join(body("running-retrospectives").split())
    assert ("It **proposes and never applies**: no edit to an overlay, a skill or a setting, no issue filed. One "
            "exception: where `docs/evidence/assessing-risk/gaps.md` exists, it appends lens-gap rows there with "
            "`scripts/gaps.py append` (step 5) and edits nothing else; whoever ran it commits the rows with its "
            "output.") in text
    step5 = text[text.index("5. **Propose.**"):text.index("6. **Report**")]
    for phrase in (
        "**Lens gaps** (`resistance-engine:assessing-risk`'s Lenses section defines one; a finding of the author's "
        "own self-review counts).",
        "for a gap a review rejected over as well as for one any other review raised, and, run on one item's id, for "
        "one found after the item shipped",
        'python3 "${CLAUDE_SKILL_DIR}/scripts/gaps.py" append --kind',
        "In any other repository, send a single item's lens gap, and any lens proposal, as skill feedback",
        "Propose a lens question only when the same kind of gap is in two or more work items",
        'python3 "${CLAUDE_SKILL_DIR}/scripts/gather.py" --all',
        "from the `rejection` friction notes and, in the resistance-engine repository, from `gaps.md`'s rows and the "
        "field reports in `docs/field-reports/`",
        "Two runs of one item are one item.",
        "Name the items and the kind of gap they share; the owner decides.",
    ):
        assert phrase in step5, phrase
    step6 = text[text.index("6. **Report**"):text.index("7. **Mark")]
    assert ("With no friction, no finding beyond self-review, and no self-review finding that is a lens gap (read "
            "their texts first), the report is one line saying so.") in step6
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_run_record_contract.py -k lens_gaps` — Expected: 1 failed.

- [ ] **Step 3: GREEN.** In `skills/running-retrospectives/SKILL.md`:

(a) In the frontmatter, after `  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/gather.py" *)`, add:

```yaml
  - Bash(python "${CLAUDE_SKILL_DIR}/scripts/gaps.py" append *)
  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/gaps.py" append *)
```

(b) Replace `It **proposes and never applies**: no edit to an overlay, a skill or a setting, no issue filed. The owner` with:

`It **proposes and never applies**: no edit to an overlay, a skill or a setting, no issue filed. One exception: where `docs/evidence/assessing-risk/gaps.md` exists, it appends lens-gap rows there with `scripts/gaps.py append` (step 5) and edits nothing else; whoever ran it commits the rows with its output. The owner`

(c) After step 5's last bullet (`... Skill feedback goes there, not into this repository's issues.`), add, as part of step 5 (three-space indent, a blank line before):

````markdown

   **Lens gaps** (`resistance-engine:assessing-risk`'s Lenses section defines one; a finding of the author's own self-review counts). Read the finding texts and friction notes in scope for them.
   - Record each lens gap once: for a gap a review rejected over as well as for one any other review raised, and, run on one item's id, for one found after the item shipped. Where `docs/evidence/assessing-risk/gaps.md` exists (the resistance-engine repository), append one row per gap:

     ```bash
     python3 "${CLAUDE_SKILL_DIR}/scripts/gaps.py" append --kind "<the gap kind, one general question in one line>" --item <item_id> --date <YYYY-MM-DD> --source "<the review and round, or who found it>"
     ```

     In any other repository, send a single item's lens gap, and any lens proposal, as skill feedback (above), naming the item and the gap kind.
   - Propose a lens question only when the same kind of gap is in two or more work items. Before proposing, run `python3 "${CLAUDE_SKILL_DIR}/scripts/gather.py" --all`: a match can lie before the last cut-off or in another item. Match gap kinds from the `rejection` friction notes and, in the resistance-engine repository, from `gaps.md`'s rows and the field reports in `docs/field-reports/`. Two runs of one item are one item. Name the items and the kind of gap they share; the owner decides. A gap whose harm can't be undone may be proposed after one item, for the owner's decision.
````

(d) In step 6, replace `With no friction and no finding beyond self-review, the report is one line saying so.` with `With no friction, no finding beyond self-review, and no self-review finding that is a lens gap (read their texts first), the report is one line saying so.`

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_run_record_contract.py tests/test_check_skill_all.py tests/test_skill_map.py` and `python3 skills/writing-skills/scripts/check-skill.py skills/running-retrospectives` — Expected: PASS and `running-retrospectives: ok`.

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add skills/running-retrospectives/SKILL.md tests/scripts/test_run_record_contract.py
git commit -m "feat(116): the retrospective records single-item lens gaps and proposes only on repeats (#47 step 10 D8)"
```

### Task 6: A rejection over a lens gap names the gap kind

**Tier:** fast — two one-line edits written out.

**Files:**
- Modify: `skills/recording-runs/SKILL.md:190`, `skills/ship/SKILL.md:55-56`
- Test: `tests/scripts/test_run_record_contract.py`

**Callers that move with this task:** `tests/scripts/test_run_record_contract.py:78-80` (no edit: "after its last run record" and "highest round" stay in step 1b).

**Reviewer looks at:**
1. Both writers say it — mutation: drop the new sentence from `ship`'s step 1b only — killed by: `test_a_rejection_over_a_lens_gap_names_its_kind`.

- Satisfies Spec AC: AC6 (friction table and step 1b)
- Decisions applied: D4; rule 2
- **Test retention:** Permanent

- [ ] **Step 1: RED.** Add after `test_ship_counts_only_this_runs_reviews_as_the_highest_round` in `tests/scripts/test_run_record_contract.py`:

```python
LENS_GAP_NOTE = ("names the gap kind as one general question in one line (`resistance-engine:assessing-risk`'s "
                 "Lenses section defines a lens gap)")


def test_a_rejection_over_a_lens_gap_names_its_kind() -> None:
    row = next(line for line in body("recording-runs").splitlines() if line.startswith("| `rejection` |"))
    assert "When it rejected over a lens gap, the note " + LENS_GAP_NOTE in row
    step = " ".join(body("ship").split("### Step 1b", 1)[1].split("### Step 1c", 1)[0].split())
    assert "When a rejection was over a lens gap, its note " + LENS_GAP_NOTE in step
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_run_record_contract.py -k lens_gap_names` — Expected: 1 failed.

- [ ] **Step 3: GREEN.**

`skills/recording-runs/SKILL.md:190`: replace

`| `rejection` | A review or audit rejected the artifact, or the owner rejected it |`

with

`| `rejection` | A review or audit rejected the artifact, or the owner rejected it. When it rejected over a lens gap, the note names the gap kind as one general question in one line (`resistance-engine:assessing-risk`'s Lenses section defines a lens gap) |`

`skills/ship/SKILL.md:55-56`: replace

```
- Add a friction note for each rejection, re-triage, phase with more than two rounds,
  owner override, hook flag or surviving mutant in this run; `[]` when there was none.
```

with

```
- Add a friction note for each rejection, re-triage, phase with more than two rounds,
  owner override, hook flag or surviving mutant in this run; `[]` when there was none.
  When a rejection was over a lens gap, its note names the gap kind as one general question
  in one line (`resistance-engine:assessing-risk`'s Lenses section defines a lens gap).
```

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_run_record_contract.py tests/test_check_skill_all.py tests/test_skill_map.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add skills/recording-runs/SKILL.md skills/ship/SKILL.md tests/scripts/test_run_record_contract.py
git commit -m "feat(116): a rejection over a lens gap names the gap kind (#47 step 10 D8)"
```

### Task 7: `ship`'s step 5 commits the rows by option and skips only when nothing was found

**Tier:** standard — per-option git steps; every edit is written out.

**Files:**
- Modify: `skills/ship/SKILL.md:206-213` (Step 5)
- Test: `tests/scripts/test_run_record_contract.py`

**Callers that move with this task:** `tests/scripts/test_run_record_contract.py:43-47, 65-68, 83-85` (no edit: step 5 stays after Step 4 and before `git worktree remove`, and Step 4 keeps its four "Retrospective (Step 5)").

**Reviewer looks at:**
1. Option 4 keeps no rows — mutation: drop the Option 4 bullet — killed by: `test_step_5_commits_gap_rows_by_option_and_skips_only_when_nothing_was_found`.
2. The skip reads across runs — mutation: restore "Skip it when the run record from Step 1b has no friction and no findings beyond self-review" — killed by: the same test.
3. Option 1's commit is named — mutation: drop "and name that commit in your final message" — killed by: the same test.

- Satisfies Spec AC: AC6 (step 5), AC5 (AC6 in full)
- Decisions applied: D5, D7, D9; rule 9
- **Test retention:** Permanent

- [ ] **Step 1: RED.** Add after `test_every_option_goes_on_to_the_retrospective` in `tests/scripts/test_run_record_contract.py`:

```python
def test_step_5_commits_gap_rows_by_option_and_skips_only_when_nothing_was_found() -> None:
    step = " ".join(body("ship").split("### Step 5: Retrospective", 1)[1].split("### Step 6", 1)[0].split())
    for phrase in (
        "It applies nothing, with one exception: where `docs/evidence/assessing-risk/gaps.md` exists, it appends "
        "lens-gap rows there through `gaps.py append`.",
        "**Options 2 and 3:** commit them on the feature branch before cleanup, and push when the branch has a PR.",
        "**Option 1:** commit them on the base branch as their own commit, and name that commit in your final "
        "message.",
        "**Option 4:** revert them (`git checkout -- docs/evidence/assessing-risk/gaps.md`) and list them in your "
        "final message for the owner to decide.",
        "Skip it only when none of the item's run records has a friction note and none of the item's "
        "`.review_log.jsonl` entries, from any run and any layer, has a finding other than `wording` or `slip`: "
        "there is nothing to analyse. Read those entries across runs, not only Step 1b's record.",
    ):
        assert phrase in step, phrase
    assert "no findings beyond self-review" not in step
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_run_record_contract.py -k step_5_commits` — Expected: 1 failed.

- [ ] **Step 3: GREEN.** In `skills/ship/SKILL.md`, replace

```
It runs in a fork, reads this item's records and returns what went wrong and what it proposes; show that to the owner. It applies nothing.

Skip it when the run record from Step 1b has no friction and no findings beyond self-review:
there is nothing to analyse. Say so in one line.
```

with

```
It runs in a fork, reads this item's records and returns what went wrong and what it proposes; show that to the owner. It applies nothing, with one exception: where `docs/evidence/assessing-risk/gaps.md` exists, it appends lens-gap rows there through `gaps.py append`. Commit those rows by the option chosen:

- **Options 2 and 3:** commit them on the feature branch before cleanup, and push when the branch has a PR.
- **Option 1:** commit them on the base branch as their own commit, and name that commit in your final message.
- **Option 4:** revert them (`git checkout -- docs/evidence/assessing-risk/gaps.md`) and list them in your final message for the owner to decide.

Skip it only when none of the item's run records has a friction note and none of the item's
`.review_log.jsonl` entries, from any run and any layer, has a finding other than `wording` or `slip`:
there is nothing to analyse. Read those entries across runs, not only Step 1b's record. Say so in one line.
```

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_run_record_contract.py tests/test_check_skill_all.py tests/test_skill_map.py` and `python3 skills/writing-skills/scripts/check-skill.py skills/ship` — Expected: PASS and `ship: ok`.

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add skills/ship/SKILL.md tests/scripts/test_run_record_contract.py
git commit -m "feat(116): ship step 5 commits gap rows by option and skips only when nothing was found (#47 step 10 D8)"
```

### Task 8: The design doc's §13 register row

**Tier:** fast — one table row written out.

**Files:**
- Modify: `docs/design/skill-architecture.md` (§13, after the B32 row)

**Callers that move with this task:** none.

**Reviewer looks at:**
1. The row exists and names its counter — mutation: drop the row — killed by: no test (a design-doc record). The checkpoint reviewer checks it by reading, against the streams plan's line 57.

**Pinned by:** no test. It is a design-doc record, not behaviour (`writing-plans/references/testing.md`: docs get no test unless the surface is already tested; nothing tests §13 today).

- Satisfies Spec AC: none (design-doc convention: `docs/plans/2026-12-06-47-step10-streams.md:57`, "C7 and D8: new §13 register rows")
- Decisions applied: P4
- **Test retention:** n/a

- [ ] **Step 1: RED** — `grep -n "^| B33 " docs/design/skill-architecture.md` — Expected: no output.

- [ ] **Step 2: GREEN.** After the line starting `| B32 |` in `docs/design/skill-architecture.md`, add:

```markdown
| B33 | Four gaps missed in one bug-fix item: an input outside its range, stale reference data, a side effect before a later failure, a "nothing happened" test with no positive control | owner's field comparison, 2026-12 (#116) | pre-#47 fork | Today's lenses raise all four (`docs/evidence/assessing-risk/2026-12-07-lens-check.md`); a shipped lens gains a question only from the same kind of gap in a second item, and a single item's gap is recorded in `docs/evidence/assessing-risk/gaps.md` (`assessing-risk`, Lenses) | (measure) |
```

- [ ] **Step 3: verify** — `grep -c "^| B33 " docs/design/skill-architecture.md` — Expected: `1`. Then `uv run pytest -q` — Expected: PASS (full suite at C3).

- [ ] **Step 4: REFACTOR** — none.

- [ ] **Step 5: commit**

```bash
git add docs/design/skill-architecture.md
git commit -m "docs(116): design §13 records the lens-growth counter (#47 step 10 D8)"
```

---

## After execution (plan end, not a task)

- Comment on #79 with the lens check's over-production (19 risks, 63 questions, High for a bug fix), linking `docs/evidence/assessing-risk/2026-12-07-lens-check.md` (spec Future work).
- Code review, survivability (both lanes, High) and `ship`, as `executing-plans`' plan end says.
