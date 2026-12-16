"""The no-model spec check run before the self-review fork (#114; #47 step 10, B1d; part of #49; #162 intent)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "specifying-work-items" / "scripts" / "check-spec.py"

GOOD = """\
# Spec: filter notes by tag

Status: draft. Triage: Work item. Risk: Medium. Lenses: external-contracts. Starts at: specifying-work-items.

**Shards:** one document — one behaviour on one entry path, two decisions.

## Main body

`get_notes` takes an optional `tag` (D1). With a tag, it returns only the caller's notes that carry it, compared
exactly (A1). An empty tag means no filter (A2).

## Slices

1. Filter by one tag on `get_notes` (AC1, AC2).

## Behaviour rules

- With a tag, only the caller's notes carrying it come back, in today's order (D1, A1).

## Capability grounding

Users can list their own notes today through `get_notes` in `src/notes/api.py`; another user's notes never come back
(`src/notes/store.py` filters by owner).

## Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | Tags are compared exactly | VERIFIED | Medium | `store.py:31` stores tags as entered | change the comparison |
| A2 | An empty tag means no filter | UNVERIFIED | Low | none | treat it as a tag |

## Risk

Risk: Medium. Lenses: external-contracts.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A client relying on today's output sees a change | external-contracts | 2 × 1 = 2 | Medium | MNC1 |

## Acceptance criteria

Fixture: Ana has notes tagged `work` and `home`; Ben has one tagged `work`.

- AC1: Given the fixture, when Ana calls `get_notes` with `tag="work"`, then only her `work` notes come back,
  in today's order.
- AC2: Given the fixture, when Ana calls with `tag=""`, then she gets every one of her notes.

## Must not change

- MNC1: Given the fixture, when Ana calls `get_notes` with no tag, then she gets 200 and both notes, each with `id`,
  `title`, `tags` and `created`.

## Non-goals

- Several tags at once.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | One optional tag on `get_notes` | A new endpoint: duplicates listing | Sam (owner), 2026-12-07 | none | — |
"""


def run(tmp_path: Path, text: str, *args: str) -> subprocess.CompletedProcess[str]:
    spec = tmp_path / "spec.md"
    spec.write_text(text, encoding="utf-8")
    for cited in ("src/notes/api.py", "src/notes/store.py"):  # the paths GOOD's capability grounding cites
        (tmp_path / cited).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / cited).touch()
    root = [] if "--root" in args else ["--root", str(tmp_path)]
    return subprocess.run([sys.executable, str(SCRIPT), str(spec), *root, *args], capture_output=True, text=True)


def errors(result: subprocess.CompletedProcess[str]) -> list[str]:
    return [line for line in result.stdout.splitlines() if ": error: " in line]


def test_a_complete_spec_passes(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD)
    assert result.returncode == 0, result.stdout
    assert errors(result) == []
    assert "0 errors" in result.stdout


@pytest.mark.parametrize("heading, needle", [
    ("## Assumptions surface", "assumptions surface"),
    ("## Risk", "## Risk"),
    ("## Acceptance criteria", "acceptance criteria"),
    ("## Must not change", "Must not change"),
    ("## Non-goals", "Non-goals"),
    ("## Slices", "Slices"),
    ("## Capability grounding", "Capability grounding"),
    ("## Behaviour rules", "Behaviour rules"),
    ("## Decision log", "Decision log"),
])
def test_a_missing_required_section_is_an_error(tmp_path: Path, heading: str, needle: str) -> None:
    result = run(tmp_path, GOOD.replace(heading + "\n", "## Notes\n"))
    assert result.returncode == 1
    assert any("missing section" in e and needle.lower() in e.lower() for e in errors(result)), result.stdout


def test_no_main_body_is_an_error(tmp_path: Path) -> None:
    text = GOOD.replace("## Main body\n", "").replace(
        "`get_notes` takes an optional `tag` (D1). With a tag, it returns only the caller's notes that carry it, "
        "compared\nexactly (A1). An empty tag means no filter (A2).\n\n", "")
    result = run(tmp_path, text)
    assert result.returncode == 1
    assert any("main body" in e for e in errors(result)), result.stdout


def test_numbered_and_decorated_headings_count(tmp_path: Path) -> None:
    text = (GOOD.replace("## Main body", "## 1. What changes")
            .replace("## Assumptions surface", "## 2. Assumptions surface")
            .replace("## Risk\n", "## 3. Risk\n")
            .replace("## Acceptance criteria", "## 4. Acceptance criteria")
            .replace("## Must not change", "## 5. `Must not change`")
            .replace("## Non-goals", "## 6. Non-goals"))
    result = run(tmp_path, text)
    assert result.returncode == 0, result.stdout


def test_must_not_change_is_not_required_for_low(tmp_path: Path) -> None:
    text = GOOD.replace("Risk: Medium", "Risk: Low")
    start = text.index("## Must not change")
    text = text[:start] + text[text.index("## Non-goals"):]
    assert run(tmp_path, text).returncode == 0


def test_must_not_change_none_is_accepted(tmp_path: Path) -> None:
    start = GOOD.index("- MNC1")
    text = GOOD[:start] + "None: the work adds a new module with no existing code to keep.\n\n" + GOOD[
        GOOD.index("## Non-goals"):]
    assert run(tmp_path, text).returncode == 0


def test_class_and_lenses_must_be_named(tmp_path: Path) -> None:
    text = GOOD.replace("Risk: Medium. Lenses: external-contracts. Starts", "Starts").replace(
        "Risk: Medium. Lenses: external-contracts.\n", "Some risk.\n")
    result = run(tmp_path, text)
    assert result.returncode == 1
    assert any("class" in e for e in errors(result)), result.stdout
    assert any("lenses" in e for e in errors(result)), result.stdout


@pytest.mark.parametrize("old, new, criterion", [
    ("- AC2: Given the fixture, when Ana calls with", "- AC2: Given the fixture, Ana calls with", "AC2"),
    ("- MNC1: Given the fixture, when Ana calls", "- MNC1: Ana calls", "MNC1"),
    ("then only her `work` notes come back", "only her `work` notes come back", "AC1"),
])
def test_a_criterion_not_in_given_when_then_is_an_error(tmp_path: Path, old: str, new: str, criterion: str) -> None:
    result = run(tmp_path, GOOD.replace(old, new))
    assert result.returncode == 1
    assert any(criterion in e and "Given / When / Then" in e for e in errors(result)), result.stdout


def test_a_criterion_continued_on_an_indented_line_counts_as_one(tmp_path: Path) -> None:
    text = GOOD.replace("- AC2: Given the fixture, when Ana calls with `tag=\"\"`, then she gets every one of her notes.",
                        "- AC2: Given the fixture\n  - when Ana calls with `tag=\"\"`,\n  - then she gets every note.")
    assert run(tmp_path, text).returncode == 0


def test_a_criteria_table_with_given_when_then_columns_passes(tmp_path: Path) -> None:
    start, end = GOOD.index("- AC1"), GOOD.index("## Must not change")
    table = ("| id | Given | When | Then |\n|---|---|---|---|\n"
             "| AC1 | the fixture | Ana calls with `tag=\"work\"` | only her `work` notes |\n"
             "| AC2 | the fixture | Ana calls with `tag=\"\"` | |\n\n")
    result = run(tmp_path, GOOD[:start] + table + GOOD[end:])
    assert result.returncode == 1
    assert [e for e in errors(result) if "AC2" in e] and not [e for e in errors(result) if "AC1" in e], result.stdout


def test_a_fixture_line_without_an_id_or_given_is_not_a_criterion(tmp_path: Path) -> None:
    text = GOOD.replace("Fixture: Ana has", "- Fixture: Ana has")
    assert run(tmp_path, text).returncode == 0


@pytest.mark.parametrize("old, new, needle", [
    ("| VERIFIED | Medium |", "| | Medium |", "VERIFIED or UNVERIFIED"),
    ("| VERIFIED | Medium |", "| VERIFIED | |", "class"),
    ("| `store.py:31` stores tags as entered |", "| |", "evidence"),
    ("| change the comparison |", "| — |", "undo"),
])
def test_an_incomplete_assumption_row_is_an_error(tmp_path: Path, old: str, new: str, needle: str) -> None:
    result = run(tmp_path, GOOD.replace(old, new))
    assert result.returncode == 1
    assert any("A1" in e and needle in e for e in errors(result)), result.stdout


def test_an_assumption_table_without_an_undo_column_is_an_error(tmp_path: Path) -> None:
    text = (GOOD.replace("| id | Assumption | Status | Class | Evidence | Undo |", "| id | Assumption | Status | Class | Evidence |")
            .replace("|---|---|---|---|---|---|\n| A1", "|---|---|---|---|---|\n| A1")
            .replace(" change the comparison |", "").replace(" treat it as a tag |", ""))
    result = run(tmp_path, text)
    assert result.returncode == 1
    assert any("Undo" in e for e in errors(result)), result.stdout


def test_a_combined_status_and_evidence_column_passes(tmp_path: Path) -> None:
    text = (GOOD.replace("| id | Assumption | Status | Class | Evidence | Undo |", "| id | Class | Assumption | Status / evidence | Undo |")
            .replace("|---|---|---|---|---|---|\n| A1", "|---|---|---|---|---|\n| A1")
            .replace("| A1 | Tags are compared exactly | VERIFIED | Medium | `store.py:31` stores tags as entered |",
                     "| A1 | Medium | Tags are compared exactly | VERIFIED: `store.py:31` stores tags as entered |")
            .replace("| A2 | An empty tag means no filter | UNVERIFIED | Low | none |",
                     "| A2 | Low | An empty tag means no filter | UNVERIFIED; none |"))
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_a_list_form_assumption_needs_every_field(tmp_path: Path) -> None:
    start, end = GOOD.index("| id | Assumption"), GOOD.index("## Risk")
    good = ("- **A1 (Medium, VERIFIED).** Tags are compared exactly. Evidence: `store.py:31`. Undo: change the "
            "comparison.\n- **A2 (Low, UNVERIFIED).** An empty tag means no filter. Evidence: none. Undo: treat it "
            "as a tag.\n\n")
    assert run(tmp_path, GOOD[:start] + good + GOOD[end:]).returncode == 0
    result = run(tmp_path, GOOD[:start] + good.replace(" Undo: treat it as a tag.", "") + GOOD[end:])
    assert result.returncode == 1
    assert any("A2" in e and "undo" in e for e in errors(result)), result.stdout


HIGH = GOOD.replace("Risk: Medium. Lenses: external-contracts.", "Risk: High. Lenses: security, external-contracts.")


def test_high_with_a_security_lens_must_say_who_could_be_harmed(tmp_path: Path) -> None:
    # #162 D22: the spec names the attacker and the harm; the controls and gaps are the design's.
    result = run(tmp_path, HIGH)
    assert result.returncode == 1
    assert any("who could be harmed" in e and "attacker" in e for e in errors(result)), result.stdout
    harmed = HIGH.replace("| id | Risk |", "**Who could be harmed, and how:** another account holder, with a valid "
                          "session, could read Ana's notes.\n\n| id | Risk |", 1)
    assert run(tmp_path, harmed).returncode == 0, run(tmp_path, harmed).stdout
    # A `## Threat model` from an approved pre-#162 spec still satisfies it, as advice to move it.
    with_model = HIGH.replace("## Acceptance criteria", "## Threat Model (CIA)\n\nC: ... I: ... A: ...\n\n"
                              "## Acceptance criteria")
    result = run(tmp_path, with_model)
    assert result.returncode == 0
    assert any("advice:" in line and "Threat Model" in line and "design" in line for line in result.stdout.splitlines())


def test_nobody_is_harmed_is_not_who_could_be_harmed(tmp_path: Path) -> None:
    # G6: the check reads the template's label, not any "harmed" (#162 D22).
    text = HIGH.replace("| id | Risk |", "Nobody is harmed: the notes are already private.\n\n| id | Risk |", 1)
    assert any("who could be harmed" in e for e in errors(run(tmp_path, text)))


@pytest.mark.parametrize("lens", ["privacy", "AI"])
def test_each_harm_lens_needs_who_could_be_harmed(tmp_path: Path, lens: str) -> None:
    # Survivability, Task 9: the security lens alone was tested; privacy and AI share the rule.
    text = GOOD.replace("Risk: Medium. Lenses: external-contracts.", f"Risk: High. Lenses: {lens}, external-contracts.")
    assert any("who could be harmed" in e for e in errors(run(tmp_path, text)))


def test_the_words_harmed_elsewhere_do_not_count(tmp_path: Path) -> None:
    text = HIGH.replace("## Non-goals\n", "## Non-goals\n\n- Saying who could be harmed.\n")
    assert any("who could be harmed" in e for e in errors(run(tmp_path, text)))


@pytest.mark.parametrize(("heading", "needle"), [("## Evidence", "Evidence"), ("## Threat model", "Threat model")])
def test_design_material_in_the_spec_is_advice(tmp_path: Path, heading: str, needle: str) -> None:
    text = GOOD.replace("## Non-goals", f"{heading}\n\nSomething.\n\n## Non-goals")
    result = run(tmp_path, text)
    assert result.returncode == 0
    assert any("advice:" in line and needle in line and "design document" in line for line in result.stdout.splitlines()), result.stdout


def test_a_scored_register_in_risk_is_advice(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD)
    assert result.returncode == 0
    assert any("advice:" in line and "register" in line and "design document" in line
               for line in result.stdout.splitlines()), result.stdout


def test_register_rows_outside_risk_get_no_register_advice(tmp_path: Path) -> None:
    # Code review, Task 9 (F7): the advice reads `## Risk` only.
    lines = [line for line in GOOD.splitlines() if not re.match(r"^\s*\|\s*\**R\d+", line)]
    text = "\n".join(lines).replace("## Non-goals\n", "## Non-goals\n\n| R9 | not a register |\n", 1)
    out = run(tmp_path, text).stdout.splitlines()
    assert not any("advice:" in line and "register" in line for line in out), out


def test_high_whose_risk_section_says_why_no_threat_model_passes(tmp_path: Path) -> None:
    text = HIGH.replace("| R1 |", "No threat model: the High comes from external-contracts; security findings are Low.\n\n| R1 |")
    assert run(tmp_path, text).returncode == 0


def test_high_without_those_lenses_needs_no_threat_model(tmp_path: Path) -> None:
    assert run(tmp_path, GOOD.replace("Risk: Medium", "Risk: High")).returncode == 0


def test_a_cited_decision_that_does_not_exist_is_an_error(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD.replace("An empty tag means no filter (A2).", "An empty tag means no filter (A2, D4)."))
    assert result.returncode == 1
    assert any("D4" in e for e in errors(result)), result.stdout


def test_ids_inside_code_blocks_are_ignored(tmp_path: Path) -> None:
    text = GOOD.replace("## Non-goals\n", "## Non-goals\n\n```\nD9 = 3\n## Not a heading\n```\n")
    assert run(tmp_path, text).returncode == 0


def test_an_overlay_section_can_be_required(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD, "--require", "Rollout plan")
    assert result.returncode == 1
    assert any("Rollout plan" in e for e in errors(result)), result.stdout
    assert run(tmp_path, GOOD.replace("## Non-goals", "## Rollout plan\n\nFlag first.\n\n## Non-goals"),
               "--require", "Rollout plan").returncode == 0


def test_long_sentences_are_advice_only(tmp_path: Path) -> None:
    long = " ".join(["word"] * 60) + "."
    result = run(tmp_path, GOOD.replace("An empty tag means no filter (A2).", long + " An empty tag means no filter (A2)."))
    assert result.returncode == 0, result.stdout
    assert "advice:" in result.stdout and "words" in result.stdout


def test_a_missing_file_exits_2(tmp_path: Path) -> None:
    result = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "nope.md")], capture_output=True, text=True)
    assert result.returncode == 2


def test_a_bullet_restating_a_table_row_is_not_checked_again(tmp_path: Path) -> None:
    text = GOOD.replace("## Risk\n", "### Applied unless you object\n\n- **A1:** exact matching.\n\n## Risk\n", 1)
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_a_class_named_above_the_table_counts_for_its_rows(tmp_path: Path) -> None:
    text = (GOOD.replace("| id | Assumption | Status | Class | Evidence | Undo |", "**Applied, Low:**\n\n| id | Assumption | Status | Evidence | Undo |")
            .replace("|---|---|---|---|---|---|\n| A1", "|---|---|---|---|---|\n| A1")
            .replace("| VERIFIED | Medium |", "| VERIFIED |").replace("| UNVERIFIED | Low |", "| UNVERIFIED |"))
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout
    assert run(tmp_path, text.replace("**Applied, Low:**", "**Applied:**")).returncode == 1


def test_a_risks_heading_counts(tmp_path: Path) -> None:
    assert run(tmp_path, GOOD.replace("## Risk\n", "## Risks\n")).returncode == 0


@pytest.mark.parametrize("line", ["Risk class: **Medium**. Lenses: external-contracts.", "risk: medium. Lenses: external-contracts."])
def test_class_line_variants_count(tmp_path: Path, line: str) -> None:
    text = GOOD.replace("Risk: Medium. Lenses: external-contracts.\n", line + "\n").replace(
        "Risk: Medium. Lenses: external-contracts. Starts", "Starts")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_a_bullet_using_when_without_an_id_or_given_is_not_a_criterion(tmp_path: Path) -> None:
    text = GOOD.replace("Fixture: Ana has", "- Fixture: when the store is empty, Ana has")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_an_unlabelled_criterion_starting_with_given_is_checked(tmp_path: Path) -> None:
    text = GOOD.replace("- AC2: Given the fixture, when Ana calls with", "- Given the fixture, Ana calls with")
    result = run(tmp_path, text)
    assert any("a criterion" in e and "Given / When / Then" in e for e in errors(result)), result.stdout


def test_a_list_form_decision_log_counts(tmp_path: Path) -> None:
    start = GOOD.index("| id | Decision")
    text = GOOD[:start] + "- D1: one optional tag on `get_notes` (Sam, owner, 2026-12-07).\n"
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_h1_sections_under_an_h1_title_count(tmp_path: Path) -> None:
    text = GOOD.replace("\n## ", "\n# ")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_not_verified_in_the_evidence_is_not_a_status(tmp_path: Path) -> None:
    text = GOOD.replace("| VERIFIED | Medium | `store.py:31` stores tags as entered |",
                        "| | Medium | not verified: `store.py:31` stores tags as entered |")
    result = run(tmp_path, text)
    assert any("A1" in e and "VERIFIED or UNVERIFIED" in e for e in errors(result)), result.stdout


def test_a_class_word_in_the_assumption_text_is_not_its_class(tmp_path: Path) -> None:
    text = GOOD.replace("| A1 | Tags are compared exactly | VERIFIED | Medium |", "| A1 | Tags are compared exactly, high priority | VERIFIED | |")
    result = run(tmp_path, text)
    assert any("A1" in e and "class" in e for e in errors(result)), result.stdout


def test_an_empty_file_reports_errors_without_crashing(tmp_path: Path) -> None:
    result = run(tmp_path, "")
    assert result.returncode == 1 and "Traceback" not in result.stderr


def test_a_class_named_above_a_list_counts_for_its_items(tmp_path: Path) -> None:
    start, end = GOOD.index("| id | Assumption"), GOOD.index("## Risk")
    items = ("**Applied unless you object (Medium):**\n\n- **A1 (VERIFIED).** Exact matching. Evidence: `store.py:31`. "
             "Undo: change it.\n- **A2 (UNVERIFIED).** Empty means none. Evidence: none. Undo: treat it as a tag.\n\n")
    assert run(tmp_path, GOOD[:start] + items + GOOD[end:]).returncode == 0
    assert run(tmp_path, GOOD[:start] + items.replace(" (Medium)", "") + GOOD[end:]).returncode == 1


def test_an_escaped_pipe_stays_inside_its_cell(tmp_path: Path) -> None:
    text = GOOD.replace("| A2 | An empty tag means no filter |", "| A2 | `tag` is `str \\| None`; empty means no filter |")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_an_unescaped_pipe_is_reported_as_a_ragged_row(tmp_path: Path) -> None:
    text = GOOD.replace("| A2 | An empty tag means no filter |", "| A2 | `tag` is `str | None` |")
    result = run(tmp_path, text)
    found = [e for e in errors(result) if "A2" in e]
    assert len(found) == 1 and "cells" in found[0] and "\\|" in found[0], result.stdout


@pytest.mark.parametrize("flag", ["## Rollout plan", "Rollout plan", "rollout PLAN", "## Rollout plan (v2)"])
def test_a_required_heading_matches_with_or_without_its_markup(tmp_path: Path, flag: str) -> None:
    text = GOOD.replace("## Non-goals", "## Rollout plan (v2)\n\nFlag first.\n\n## Non-goals")
    assert run(tmp_path, text, "--require", flag).returncode == 0


def test_a_required_heading_matches_whole_words(tmp_path: Path) -> None:
    text = GOOD.replace("## Non-goals", "## Explanation\n\nWhy.\n\n## Non-goals")
    assert run(tmp_path, text, "--require", "Plan").returncode == 1


def test_a_file_that_is_not_utf8_exits_2(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# Spec\n\xff\xfe broken\n")
    result = subprocess.run([sys.executable, str(SCRIPT), str(spec)], capture_output=True, text=True)
    assert result.returncode == 2 and "Traceback" not in result.stderr


def test_an_unlabelled_criterion_with_when_and_then_but_no_given_is_checked(tmp_path: Path) -> None:
    text = GOOD.replace("- AC2: Given the fixture, when Ana calls with", "- When Ana calls with")
    result = run(tmp_path, text)
    assert any("a criterion" in e and "Given / When / Then" in e for e in errors(result)), result.stdout


LIST = ("- **A1 (Medium, VERIFIED).** Tags are compared exactly. Evidence: `store.py:31`. Undo: change the comparison.\n"
        "- **A2 (Low, UNVERIFIED).** An empty tag means no filter. Evidence: none. Undo: treat it as a tag.\n\n")


def _with_list(items: str) -> str:
    return GOOD[:GOOD.index("| id | Assumption")] + items + GOOD[GOOD.index("## Risk"):]


def test_not_verified_in_a_list_item_is_not_a_status(tmp_path: Path) -> None:
    result = run(tmp_path, _with_list(LIST.replace("(Low, UNVERIFIED)", "(Low, not verified)")))
    assert any("A2" in e and "VERIFIED or UNVERIFIED" in e for e in errors(result)), result.stdout


def test_a_class_word_in_list_prose_is_not_its_class(tmp_path: Path) -> None:
    result = run(tmp_path, _with_list(LIST.replace("(Low, UNVERIFIED).** An empty tag", "(UNVERIFIED).** A never high-risk empty tag")))
    assert any("A2" in e and "class" in e for e in errors(result)), result.stdout


def test_a_list_item_may_say_rollback_or_if_it_changes(tmp_path: Path) -> None:
    text = _with_list(LIST.replace("Undo: change the comparison.", "Rollback: change the comparison.")
                      .replace("Undo: treat it as a tag.", "If it changes: treat it as a tag."))
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_the_lenses_end_at_the_sentence(tmp_path: Path) -> None:
    text = GOOD.replace("Risk: Medium. Lenses: external-contracts.", "Risk: High. Lenses: data-integrity. Next: AI audit.")
    assert not any("Threat Model" in e for e in errors(run(tmp_path, text)))


def test_another_documents_decision_id_is_not_checked(tmp_path: Path) -> None:
    text = GOOD.replace("An empty tag means no filter (A2).", "An empty tag means no filter (A2), as the epic's D3 says.")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_mentioning_a_threat_model_without_a_reason_does_not_waive_it(tmp_path: Path) -> None:
    text = HIGH.replace("| R1 |", "Threat model: TODO.\n\n| R1 |")
    assert any("who could be harmed" in e for e in errors(run(tmp_path, text)))


def test_an_id_after_a_slash_is_still_checked(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD.replace("takes an optional `tag` (D1)", "takes an optional `tag` (D1/D9)"))
    assert any("D9" in e for e in errors(result)), result.stdout


def test_a_typographic_apostrophe_marks_another_documents_id(tmp_path: Path) -> None:
    text = GOOD.replace("An empty tag means no filter (A2).", "An empty tag means no filter (A2), as the epic’s D3 says.")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_not_verified_elsewhere_in_a_list_item_keeps_its_status(tmp_path: Path) -> None:
    text = _with_list(LIST.replace("Tags are compared exactly.", "Tags are compared exactly; the caller side is not verified by tests."))
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_a_labelled_fixture_bullet_with_when_and_then_is_not_a_criterion(tmp_path: Path) -> None:
    text = GOOD.replace("Fixture: Ana has", "- Fixture: when the store is empty, then the seed adds Ana's notes. Ana has")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


# --- #162: the intent's gate items a script can decide (Audit rule 3, points 1 and 3) ------------------------------


def test_future_work_is_no_longer_required(tmp_path: Path) -> None:
    # #162 D3: `## Non-goals` replaces `## Future work` in the intent.
    assert "## Future work" not in GOOD
    assert run(tmp_path, GOOD).returncode == 0


def test_a_spec_with_no_shard_result_is_an_error(tmp_path: Path) -> None:
    # #162 point 3: the shard step always runs, and its result is in the header.
    result = run(tmp_path, GOOD.replace("**Shards:** one document — one behaviour on one entry path, two decisions.\n", ""))
    assert result.returncode == 1
    assert any("shard" in e.lower() for e in errors(result)), result.stdout


def test_a_shard_line_below_the_header_does_not_count(tmp_path: Path) -> None:
    moved = GOOD.replace("**Shards:** one document — one behaviour on one entry path, two decisions.\n", "").replace(
        "## Non-goals\n", "## Non-goals\n\nShards: one document.\n")
    assert any("shard" in e.lower() for e in errors(run(tmp_path, moved)))


def test_a_spec_with_no_status_line_is_an_error(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD.replace("Status: draft. ", ""))
    assert result.returncode == 1
    assert any("status" in e.lower() for e in errors(result)), result.stdout


OPEN = GOOD.replace("## Decision log", "## Open questions\n\n- Q1: May a tag hold a comma? (owner)\n\n## Decision log")


@pytest.mark.parametrize("status", ["Status: `[SPEC-APPROVED]` Sam, 2026-12-08.", "**Status:** `APPROVED - INDEPENDENT AUDIT`."])
def test_an_approved_spec_with_an_open_question_is_an_error(tmp_path: Path, status: str) -> None:
    # Audit rule 3: an open owner question is the script's to report, not an audit finding.
    assert run(tmp_path, OPEN).returncode == 0  # open while the spec waits for the owner
    result = run(tmp_path, OPEN.replace("Status: draft.", status))
    assert result.returncode == 1
    assert any("Q1" in e and "open" in e for e in errors(result)), result.stdout
    answered = OPEN.replace("(owner)", "(owner) Answered: no, D1.").replace("Status: draft.", status)
    assert run(tmp_path, answered).returncode == 0, run(tmp_path, answered).stdout


def test_a_path_in_capability_grounding_that_does_not_exist_is_an_error(tmp_path: Path) -> None:
    # Audit rule 3: citations resolve. A control the intent relies on is confirmed, not recalled (point 1).
    result = run(tmp_path, GOOD.replace("`src/notes/store.py` filters", "`src/notes/guard.py:12` filters"))
    assert result.returncode == 1
    assert any("src/notes/guard.py" in e for e in errors(result)), result.stdout


def test_symbols_and_urls_in_capability_grounding_are_not_paths(tmp_path: Path) -> None:
    text = GOOD.replace("(`src/notes/store.py` filters by owner)",
                        "(`src/notes/store.py:31` filters by owner, `Store.list`, `owner_id`, see `https://example.com/a/b`)")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_the_root_defaults_to_the_specs_repository(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "docs" / "specs").mkdir(parents=True)
    (tmp_path / "src" / "notes").mkdir(parents=True)
    for name in ("api.py", "store.py"):
        (tmp_path / "src" / "notes" / name).touch()
    spec = tmp_path / "docs" / "specs" / "spec.md"
    spec.write_text(GOOD, encoding="utf-8")
    result = subprocess.run([sys.executable, str(SCRIPT), str(spec)], capture_output=True, text=True, cwd=REPO)
    assert result.returncode == 0, result.stdout


def test_a_directory_path_with_no_extension_is_checked(tmp_path: Path) -> None:
    # A path is anything holding a `/`, not only a file with an extension (G1 checkpoint fault F6).
    result = run(tmp_path, GOOD.replace("`src/notes/store.py` filters", "`src/notes/guards` filters"))
    assert any("src/notes/guards" in e for e in errors(result)), result.stdout
    (tmp_path / "src" / "notes" / "guards").mkdir(parents=True)
    assert run(tmp_path, GOOD.replace("`src/notes/store.py` filters", "`src/notes/guards` filters")).returncode == 0


def test_a_glob_in_capability_grounding_is_not_a_path(tmp_path: Path) -> None:
    # Plan register RA5: `hooks/**` or `src/*.py` names a set of files, not one that must exist.
    text = GOOD.replace("(`src/notes/store.py` filters by owner)", "(`src/notes/store.py` filters by owner; `hooks/**`, `src/*.py`)")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_awaiting_approval_is_not_approved(tmp_path: Path) -> None:
    # Plan register RA5: the marker counts only as the status's value, not anywhere on the line.
    text = OPEN.replace("Status: draft.", "Status: draft, awaiting `[SPEC-APPROVED]` from Sam.")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


# --- G1 checkpoint review: faults that survived the suite -----------------------------------------------------------


def test_an_open_question_in_a_table_blocks_approval(tmp_path: Path) -> None:
    # The open-questions check reads table rows as well as list items (fault: table rows dropped).
    table = GOOD.replace("## Decision log", "## Open questions\n\n| Id | Question | Who |\n|---|---|---|\n"
                         "| Q1 | May a tag hold a comma? | owner |\n\n## Decision log")
    approved = table.replace("Status: draft.", "**Status:** `[SPEC-APPROVED]` Sam, 2026-12-08.")
    result = run(tmp_path, approved)
    assert any("Q1" in e and "open" in e for e in errors(result)), result.stdout
    answered = approved.replace("| owner |", "| owner. Answered: no, D1. |")
    assert run(tmp_path, answered).returncode == 0, run(tmp_path, answered).stdout


@pytest.mark.parametrize("word", ["Answered", "Decided", "Resolved", "Withdrawn"])
def test_each_closing_word_closes_an_open_question(tmp_path: Path, word: str) -> None:
    text = OPEN.replace("(owner)", f"(owner) {word}: D1.").replace("Status: draft.", "Status: `[SPEC-APPROVED]` Sam.")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_a_status_line_below_the_header_does_not_count(tmp_path: Path) -> None:
    moved = GOOD.replace("Status: draft. ", "").replace("## Non-goals\n", "## Non-goals\n\nStatus: draft.\n")
    assert any("`Status:`" in e for e in errors(run(tmp_path, moved))), run(tmp_path, moved).stdout


def test_a_bare_file_name_in_capability_grounding_is_checked(tmp_path: Path) -> None:
    # A token with a known extension and no `/` is a path too (`README.md`, `RISK.md`).
    text = GOOD.replace("`src/notes/store.py` filters", "`src/notes/store.py` and `RISK.md` filter")
    assert any("RISK.md" in e for e in errors(run(tmp_path, text)))
    (tmp_path / "RISK.md").touch()
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


@pytest.mark.parametrize("cited", ["src/notes/store.py:31-40", "src/notes/store.py:31–40"])
def test_a_line_range_suffix_is_dropped(tmp_path: Path, cited: str) -> None:
    text = GOOD.replace("`src/notes/store.py` filters", f"`{cited}` filters")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


@pytest.mark.parametrize("glob", ["src/notes/?.py", "src/{api,store}.py", "src/[ab].py"])
def test_every_glob_form_is_not_a_path(tmp_path: Path, glob: str) -> None:
    text = GOOD.replace("(`src/notes/store.py` filters by owner)", f"(`src/notes/store.py` filters by owner; `{glob}`)")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


# --- Code review (whole branch): citations the template asks for, and approval forms --------------------------------


@pytest.mark.parametrize("cited", ["src/notes/store.py:owner_filter", "src/notes/store.py::owner_filter",
                                   "src/notes/store.py#L3", "store.py"])
def test_a_file_and_symbol_citation_is_checked_by_its_file(tmp_path: Path, cited: str) -> None:
    # The template asks for each control's "file and symbol"; a bare name may live in a subfolder.
    text = GOOD.replace("`src/notes/store.py` filters", f"`{cited}` filters")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout
    missing = GOOD.replace("`src/notes/store.py` filters", f"`{cited.replace('store', 'guard')}` filters")
    assert run(tmp_path, missing).returncode == 1, run(tmp_path, missing).stdout


@pytest.mark.parametrize("token", ["/notes", "text/plain", "and/or", "owner/repo", "/etc/passwd"])
def test_routes_mime_types_and_prose_slashes_are_not_repository_paths(tmp_path: Path, token: str) -> None:
    text = GOOD.replace("(`src/notes/store.py` filters by owner)", f"(`src/notes/store.py` filters by owner; `{token}`)")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_a_path_that_escapes_the_root_is_an_error(tmp_path: Path) -> None:
    text = GOOD.replace("`src/notes/store.py` filters", "`src/../../outside.py` filters")
    assert run(tmp_path, text).returncode == 1


@pytest.mark.parametrize("status", ["Status: approved by Sam, 2026-12-04 (`[SPEC-APPROVED]`).",
                                    "**Status:** Amended: D4, signed off by Sam, 2026-12-08."])
def test_an_approval_in_prose_or_after_an_amendment_still_blocks_an_open_question(tmp_path: Path, status: str) -> None:
    result = run(tmp_path, OPEN.replace("Status: draft.", status))
    assert any("Q1" in e and "open" in e for e in errors(result)), result.stdout


@pytest.mark.parametrize("status", ["Status: draft, waiting on Q1 and `[SPEC-APPROVED]`.",
                                    "Status: draft; not yet signed off by Sam.",
                                    "Status: in review, pending `[SPEC-APPROVED]`."])
def test_a_status_waiting_for_approval_is_not_approved(tmp_path: Path, status: str) -> None:
    assert run(tmp_path, OPEN.replace("Status: draft.", status)).returncode == 0


def test_a_high_spec_after_its_audit_may_still_wait_on_the_owner(tmp_path: Path) -> None:
    # High: the audit passes before the owner answers (step 11), so only the owner's approval closes the questions.
    high = OPEN.replace("Status: draft.", "**Status:** `APPROVED - INDEPENDENT AUDIT`.").replace("Risk: Medium", "Risk: High")
    assert not any("Q1" in e for e in errors(run(tmp_path, high))), run(tmp_path, high).stdout


def test_a_question_that_mentions_a_closing_word_is_still_open(tmp_path: Path) -> None:
    text = OPEN.replace("May a tag hold a comma?", "Who decided the casing?").replace(
        "Status: draft.", "Status: `[SPEC-APPROVED]` Sam.")
    assert any("Q1" in e for e in errors(run(tmp_path, text)))


def test_none_under_open_questions_is_not_a_question(tmp_path: Path) -> None:
    text = GOOD.replace("## Decision log", "## Open questions\n\n- None.\n\n## Decision log").replace(
        "Status: draft.", "Status: `[SPEC-APPROVED]` Sam.")
    assert run(tmp_path, text).returncode == 0, run(tmp_path, text).stdout


def test_an_existing_file_outside_the_root_does_not_count(tmp_path: Path) -> None:
    # Survivability M3: a path that leaves the root fails even when a file is there.
    outside = tmp_path.parent / f"{tmp_path.name}-outside.py"
    outside.touch()
    text = GOOD.replace("`src/notes/store.py` filters", f"`src/../../{outside.name}` filters")
    result = run(tmp_path, text)
    assert any(outside.name in e for e in errors(result)), result.stdout


def test_approved_before_planning_is_approved(tmp_path: Path) -> None:
    # Code review round 2: "before" is not a not-yet word.
    text = OPEN.replace("Status: draft.", "Status: approved before planning by Sam (`[SPEC-APPROVED]`).")
    assert any("Q1" in e for e in errors(run(tmp_path, text)))


def test_a_bare_name_found_only_in_node_modules_does_not_count(tmp_path: Path) -> None:
    (tmp_path / "node_modules" / "pkg").mkdir(parents=True)
    (tmp_path / "node_modules" / "pkg" / "guard.py").touch()
    text = GOOD.replace("`src/notes/store.py` filters", "`guard.py` filters")
    assert any("guard.py" in e for e in errors(run(tmp_path, text)))
