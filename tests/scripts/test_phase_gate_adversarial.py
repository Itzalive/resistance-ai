"""Adversarial cases for phase-gate.py from #63's code review: shapes this repository's own specs and plans have, or a
steered phase session could write, that must not pass a gate."""
from __future__ import annotations

import runpy
from pathlib import Path

import pytest
from test_phase_gate import (BRANCH, HIGH_ROWS, PLAN, SPEC, Repo, at, base_records, base_reviews, entry, fails, git,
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


@pytest.mark.parametrize("cls", ["Medium → High", "Now High", "_High_", "New: High"])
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
    fails(repo.gate("plan"), "plan", "doesn't start with")


def test_a_slow_read_fails_the_gate_with_a_reason(repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    repo.build()
    gate = runpy.run_path(str(REPO / "skills" / "build" / "scripts" / "phase-gate.py"))
    monkeypatch.setitem(gate["main"].__globals__, "GIT_TIMEOUT", 0.0)
    monkeypatch.chdir(repo.orchestrator)
    assert gate["main"](["plan", "--branch", BRANCH, "--item", "63", "--spec", SPEC, "--plan", PLAN]) == 1
    assert capsys.readouterr().out.startswith("FAIL plan: git took longer than")
