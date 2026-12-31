"""Adversarial cases for phase-gate.py from #63's code review: shapes this repository's own specs and plans have, or a
steered phase session could write, that must not pass a gate."""
from __future__ import annotations

import runpy
from pathlib import Path

import pytest
from test_phase_gate import (BRANCH, CREATOR, HIGH_ROWS, PLAN, SPEC, Repo, at, base_records, base_reviews, entry, fails, git,
                             jsonl, passes, plan, record, repo, spec)  # noqa: F401

REPO = Path(__file__).resolve().parents[2]
HEAD = "| id | Risk | Lens | I × L | Class | Mitigation |\n|---|---|---|---|---|---|\n"
OPEN = "| R9 | Data loss | data-integrity | 3 × 3 | High | owner decides |"


def test_spec_draft_status_that_mentions_the_marker(repo: Repo) -> None:
    """The draft waits for `[SPEC-APPROVED]`, so approval moves the marker without changing its count."""
    repo.write({SPEC: spec(status="Draft. Audited; waits for the owner's `[SPEC-APPROVED]`.")})
    repo.commit("spec draft", at("09:05:00"))
    repo.write({SPEC: spec()})
    repo.commit("spec approved", at("10:00:00"))
    repo.write({".review_log.jsonl": jsonl(base_reviews()[:1]),
                ".run_records.jsonl": jsonl([record("09:06:00", {"INDEPENDENT_AUDIT": 1})])})
    repo.commit("logs", at("10:00:01"))
    fails(repo.gate("spec", plan_path=None), "spec", "older than")


def test_medium_marker_with_latest_audit_rejected(repo: Repo) -> None:
    reviews = [entry("INDEPENDENT_AUDIT", "REJECTED", "09:00:00")]
    repo.build(spec_text=spec(risk="Medium", status="`APPROVED - INDEPENDENT AUDIT`, 2026-12-01."), reviews=reviews)
    fails(repo.gate("spec", plan_path=None), "spec", "REJECTED")


def test_high_row_in_a_second_register_table(repo: Repo) -> None:
    repo.build(plan_text=plan(rows=[*HIGH_ROWS, "", "Added after the amendment:", "", HEAD + OPEN]))
    fails(repo.gate("plan"), "plan", "R9")


def test_high_row_after_a_blank_line(repo: Repo) -> None:
    repo.build(plan_text=plan(rows=[*HIGH_ROWS, "", OPEN]))
    fails(repo.gate("plan"), "plan", "R9")


def test_high_row_with_an_unescaped_pipe(repo: Repo) -> None:
    repo.build(plan_text=plan(rows=["| R9 | `a | b` loses data | data-integrity | 3 × 3 | High | owner decides |"]))
    fails(repo.gate("plan"), "plan", "R9")


@pytest.mark.parametrize("cell", ["Asked Sam (owner), 2026-12-22", "decided: D9, D3", "to be decided: owner, 2026-12-30",
                                  "not yet accepted: AR2"])
def test_undecided_forms(repo: Repo, cell: str) -> None:
    repo.build(plan_text=plan(rows=[f"| R9 | Data loss | data | 3 × 3 | High | {cell} |"]))
    fails(repo.gate("plan"), "plan", "R9")


@pytest.mark.parametrize("cls", ["Medium → High", "Medium -> High", "Medium to High", "Medium; High until decided", "Now High",
                                 "_High_", "New: High"])
def test_class_cell_forms(repo: Repo, cls: str) -> None:
    repo.build(plan_text=plan(rows=[f"| R9 | Data loss | data | 3 × 3 | {cls} | owner decides |"]))
    fails(repo.gate("plan"), "plan", "R9")


def test_another_issues_accepted_risk(repo: Repo) -> None:
    text = spec().replace("**Accepted risks:** AR2, a stale tag cache for a minute.", "Usage follows #185 AR2.")
    repo.build(spec_text=text)
    fails(repo.gate("plan"), "plan", "R3")


def test_class_is_the_higher_of_spec_and_plan(repo: Repo) -> None:
    repo.build(plan_text=plan(risk="Medium"))
    passes(repo.gate("plan"), "plan", "high")


def test_no_checkpoint_groups(repo: Repo) -> None:
    text = plan().replace("## Checkpoints", "## Groups")
    reviews = [r for r in base_reviews() if r["ts"] not in (at("13:00:00"), at("14:00:00"))]
    repo.build(plan_text=text, reviews=reviews)
    fails(repo.gate("execution"), "execution", "group")


def test_spec_that_is_part_of_the_item(repo: Repo) -> None:
    """A spec titled `(#99, part of #63)` is not item 63's."""
    repo.build(spec_text=spec(title="# Tags (#99, part of #63 step 2)"))
    fails(repo.gate("spec", plan_path=None), "spec", "name")


def test_unsigned_amendment_blocks_later_gates(repo: Repo) -> None:
    repo.build(spec_text=spec(status="Amended: D4, waits for the owner's sign-off."))
    for phase in ("plan", "execution", "ship"):
        fails(repo.gate(phase), phase, "doesn't start with")


@pytest.mark.parametrize("phase", ["plan", "execution", "ship"])
def test_an_unsigned_amendment_behind_the_old_marker_blocks_later_gates(repo: Repo, phase: str) -> None:
    status = "`[SPEC-APPROVED]` by the owner, 2026-12-01. Amended: D4, waits for the owner's sign-off."
    repo.build(spec_text=spec(status=status))
    fails(repo.gate(phase), phase, "an amendment waits for its sign-off")


@pytest.mark.parametrize("other", ["#185 AR2", "#185's AR2", "AR2 of #185", "none.\n\n## Known issues\n\n- AR2 is a name"])
def test_only_an_accepted_risk_of_this_spec_counts(repo: Repo, other: str) -> None:
    repo.build(spec_text=spec().replace("AR2, a stale tag cache for a minute.", other))
    fails(repo.gate("plan"), "plan", "R3")


def test_a_high_row_in_a_second_register_section(repo: Repo) -> None:
    repo.build(plan_text=plan() + "\n## Risk register (added by the assessor)\n\n" + HEAD + OPEN + "\n")
    fails(repo.gate("plan"), "plan", "R9")


@pytest.mark.parametrize("row", ["| R9 | Data loss | data | 3 × 3 | High |",
                                 "| R9 | `a | b` | 3 × 3 | Low | High | owner decides |"])
def test_a_row_with_the_wrong_number_of_cells(repo: Repo, row: str) -> None:
    repo.build(plan_text=plan(rows=[*HIGH_ROWS, row]))
    fails(repo.gate("plan"), "plan", "register row R9 has")


def test_a_register_with_no_table(repo: Repo) -> None:
    text = plan()
    start = text.index("## Risk register")
    end = text.index("\n## ", start + 1)
    repo.build(plan_text=text[:start] + "## Risk register\n\nR9 is High; the owner decides.\n" + text[end:])
    fails(repo.gate("plan"), "plan", "has no table")


def test_what_the_owner_did_decide_still_passes(repo: Repo) -> None:
    """Controls: a High spec the owner approved over a rejected audit, a closed row, and the citation forms in use."""
    text = spec().replace("| D3 |", "| D5 | A tag cap. | None. | default, Medium |\n| D3 |")
    rows = [*HIGH_ROWS, "| R9 | x | c | 1 × 1 | Closed: MNC1 @ abc1234 | none |"]
    rows += [f"| R{n} | x | c | 3 × 3 | {cells} |" for n, cells in enumerate(
        ["High | decided: D3, D5", "High (accepted: AR2) | none", "High: decided: D3 | none", "High | Task 4 — decided: D3",
         "High | [decided: D3]"], 10)]
    reviews = [{**row, "verdict": "REJECTED"} if row["phase"] == "INDEPENDENT_AUDIT" else row for row in base_reviews()]
    repo.build(spec_text=text, plan_text=plan(rows=rows), reviews=reviews)
    passes(repo.gate("spec", plan_path=None), "spec")
    passes(repo.gate("plan"), "plan")


def test_a_slow_read_fails_the_gate_with_a_reason(repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    repo.build()
    gate = runpy.run_path(str(REPO / "skills" / "build" / "scripts" / "phase-gate.py"))
    monkeypatch.setitem(gate["main"].__globals__, "GIT_TIMEOUT", 0.0)
    monkeypatch.chdir(repo.orchestrator)
    assert gate["main"](["plan", "--branch", BRANCH, "--item", "63", "--spec", SPEC, "--plan", PLAN,
                         "--yes-from", CREATOR]) == 1
    assert capsys.readouterr().out.startswith("FAIL plan: git took longer than")
