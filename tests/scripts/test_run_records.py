"""Run records at the end of every run (design §11, #15, E12): the shape the CLI accepts."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import isolated  # noqa: F401 (autouse)

CLI = Path("skills/recording-runs/scripts/review-log.py").resolve()

TRIVIAL_RUN = {
    "item_id": "fix-title-message",
    "skill": "build",
    "triage": {"size": "trivial", "risk_class": "low"},
    "reviews": {"CODE_REVIEW": 1},
    "findings": {},
    "tokens": {},
    "friction": [],
}


def record(tmp_path: Path, entry: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(CLI), "run-record", "--from", "-"], cwd=tmp_path,
                          input=json.dumps(entry), capture_output=True, text=True, encoding="utf-8")


def written(tmp_path: Path) -> list[dict]:
    return [json.loads(line) for line in (tmp_path / ".run_records.jsonl").read_text(encoding="utf-8").splitlines()]


def refused(tmp_path: Path, entry: object, message: str) -> None:
    tmp_path = tmp_path / f"refused-{len(list(tmp_path.iterdir()))}"
    tmp_path.mkdir()
    result = record(tmp_path, entry)
    assert result.returncode == 2, result.stdout
    assert message in result.stderr
    assert not (tmp_path / ".run_records.jsonl").exists()


def test_a_run_without_a_plan_is_one_line(tmp_path: Path) -> None:
    result = record(tmp_path, TRIVIAL_RUN)
    assert result.returncode == 0, result.stderr
    [line] = written(tmp_path)
    assert {k: v for k, v in line.items() if k != "ts"} == TRIVIAL_RUN


@pytest.mark.parametrize("skill", ["explore", "design", "build", "ship", "debugging", "writing-skills",
                                   "defining-architecture", "running-retrospectives", "configure"])
def test_every_phase_and_direct_skill_can_record_a_run(tmp_path: Path, skill: str) -> None:
    assert record(tmp_path, {**TRIVIAL_RUN, "skill": skill}).returncode == 0


def test_a_run_with_no_triage_records_null(tmp_path: Path) -> None:
    entry = {**TRIVIAL_RUN, "skill": "running-retrospectives", "item_id": "all", "triage": None, "reviews": {}}
    assert record(tmp_path, entry).returncode == 0
    assert written(tmp_path)[0]["triage"] is None


@pytest.mark.parametrize("field", ["skill", "triage", "reviews", "friction", "findings", "tokens"])
def test_every_run_names_its_core_fields(tmp_path: Path, field: str) -> None:
    refused(tmp_path, {k: v for k, v in TRIVIAL_RUN.items() if k != field}, field)


def test_usage_mnc2_a_token_count_is_a_number(tmp_path: Path) -> None:
    """#185 MNC2: `tokens` keeps its shape."""
    refused(tmp_path, {**TRIVIAL_RUN, "tokens": {"planning": "x"}}, "tokens[planning]")


@pytest.mark.parametrize("triage, message", [
    ({"size": "tiny", "risk_class": "low"}, "size"),
    ({"size": "trivial", "risk_class": "none"}, "risk_class"),
    ({"size": "trivial"}, "risk_class"),
    ("Trivial, Low", "triage"),
])
def test_triage_uses_the_triage_names(tmp_path: Path, triage: object, message: str) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "triage": triage}, message)


def test_unknown_skill_is_refused(tmp_path: Path) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "skill": "building"}, "skill")


def test_review_rounds_are_counted_by_phase(tmp_path: Path) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "reviews": {"CODE_REVIEWS": 1}}, "phase")
    refused(tmp_path, {**TRIVIAL_RUN, "reviews": {"CODE_REVIEW": 0}}, "reviews")


def test_plan_fields_come_together(tmp_path: Path) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "plan": "docs/plans/x.md", "tasks": 2}, "tiers")
    refused(tmp_path, {**TRIVIAL_RUN, "tasks": 2}, "plan")


def friction(kind: str, **extra: str) -> dict[str, str]:
    return {"kind": kind, "note": "Audit rejected the empty-list behaviour twice.", **extra}


def test_a_friction_note_is_kept(tmp_path: Path) -> None:
    entry = {**TRIVIAL_RUN, "friction": [friction("owner-override")]}
    assert record(tmp_path, entry).returncode == 0
    assert written(tmp_path)[0]["friction"] == [friction("owner-override")]


@pytest.mark.parametrize("note, message", [
    ({"kind": "annoyance", "note": "x"}, "kind"),
    ({"kind": "rejection", "note": " "}, "note"),
    ({"kind": "rejection"}, "note"),
])
def test_friction_needs_a_known_kind_and_a_note(tmp_path: Path, note: dict, message: str) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "friction": [note]}, message)


def test_a_re_triage_names_both_classes(tmp_path: Path) -> None:
    raised = friction("re-triage", **{"from": "medium", "to": "high"})
    assert record(tmp_path, {**TRIVIAL_RUN, "friction": [raised]}).returncode == 0
    refused(tmp_path, {**TRIVIAL_RUN, "friction": [friction("re-triage")]}, "from")
    refused(tmp_path, {**TRIVIAL_RUN, "friction": [friction("re-triage", **{"from": "low", "to": "low"})]}, "differ")


def test_classes_are_only_on_a_re_triage(tmp_path: Path) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "friction": [friction("rejection", **{"from": "low", "to": "high"})]}, "re-triage")


def test_a_missed_hand_back_is_recorded_without_classes(tmp_path: Path) -> None:
    """#63 rule 16, AC16: a session that amended a spec another session owns says so."""
    missed = friction("missed-hand-back")
    assert record(tmp_path, {**TRIVIAL_RUN, "friction": [missed]}).returncode == 0
    assert written(tmp_path)[0]["friction"] == [missed]
    refused(tmp_path, {**TRIVIAL_RUN, "friction": [friction("missed-hand-back", **{"from": "low", "to": "high"})]},
            "only for a re-triage")


def test_more_than_two_rounds_needs_its_friction_note(tmp_path: Path) -> None:
    busy = {**TRIVIAL_RUN, "reviews": {"INDEPENDENT_AUDIT": 3}}
    refused(tmp_path, busy, "review-rounds")
    assert record(tmp_path, {**busy, "friction": [friction("review-rounds")]}).returncode == 0


def test_surviving_mutants_need_their_friction_note(tmp_path: Path) -> None:
    survived = {**TRIVIAL_RUN, "reviews": {"SURVIVABILITY": 1}, "findings": {"survivability": {"weak-test": 2}}}
    refused(tmp_path, survived, "surviving-mutants")
    assert record(tmp_path, {**survived, "friction": [friction("surviving-mutants")]}).returncode == 0


def test_rounds_are_the_highest_round_so_clean_checkpoints_pass(tmp_path: Path) -> None:
    # Each checkpoint's rounds restart at 1, so three clean checkpoints record 1, not 3.
    assert record(tmp_path, {**TRIVIAL_RUN, "reviews": {"CHECKPOINT_REVIEW": 1, "CODE_REVIEW": 2}}).returncode == 0


@pytest.mark.parametrize("rounds", [True, -1, 1.5])
def test_rounds_are_whole_numbers(tmp_path: Path, rounds: object) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "reviews": {"CODE_REVIEW": rounds}}, "reviews")


@pytest.mark.parametrize("note", ["rejected twice", {"kind": "rejection", "note": "x", "who": "owner"}])
def test_friction_notes_are_objects_with_known_keys(tmp_path: Path, note: object) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "friction": [note]}, "friction")


def test_triage_has_no_other_keys(tmp_path: Path) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "triage": {"size": "small", "risk_class": "low", "lenses": "x"}}, "triage")


def test_zero_survivors_need_no_note(tmp_path: Path) -> None:
    entry = {**TRIVIAL_RUN, "reviews": {"SURVIVABILITY": 1}, "findings": {"survivability": {"weak-test": 0}}}
    assert record(tmp_path, entry).returncode == 0


def test_findings_need_a_review_of_their_layer(tmp_path: Path) -> None:
    refused(tmp_path, {**TRIVIAL_RUN, "reviews": {}, "findings": {"code-review": {"real-bug": 1}}}, "CODE_REVIEW")
    refused(tmp_path, {**TRIVIAL_RUN, "findings": {"self-review": {"wording": 1}}}, "self-review")
    ok = {**TRIVIAL_RUN, "reviews": {"SPEC_REVIEW": 1}, "findings": {"self-review": {"wording": 1}}}
    assert record(tmp_path, ok).returncode == 0
