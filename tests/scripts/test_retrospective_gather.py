"""running-retrospectives' gather script (design §11, #6): what it reads and what it counts."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from log_support import CONFIG, REPO, append, git, init, isolated, load  # noqa: F401 (autouse isolation)
from log_support import run_record as run_record_cli
from test_session_usage import Transcripts, message, transcripts  # noqa: F401 (transcripts is a fixture)

GATHER = Path("skills/running-retrospectives/scripts/gather.py").resolve()


def run_record(item: str, ts: str, risk: str | None = "low", friction: list | None = None, **extra: object) -> dict:
    return {"ts": ts, "item_id": item, "skill": "build",
            "triage": None if risk is None else {"size": "small", "risk_class": risk},
            "reviews": {"CODE_REVIEW": 1}, "findings": {}, "tokens": {}, "friction": friction or [], **extra}


def review(item: str, ts: str, verdict: str = "APPROVED", **extra: object) -> dict:
    return {"ts": ts, "item_id": item, "skill": "reviewing-code", "phase": "CODE_REVIEW", "round": 1,
            "verdict": verdict, "orchestrator": "opus", "reviewer_model": "claude-opus-5-5",
            "independence": "fresh-context", "risk_class": "low",
            "findings": [{"severity": "important", "kind": "real-bug", "text": "x"}] if verdict == "REJECTED" else [],
            **extra}


def write(path: Path, rows: list[object]) -> None:
    path.write_text("".join((row if isinstance(row, str) else json.dumps(row)) + "\n" for row in rows), encoding="utf-8")


def gather(tmp_path: Path, *args: str) -> dict:
    result = subprocess.run([sys.executable, str(GATHER), *args], cwd=tmp_path, capture_output=True, text=True,
                            encoding="utf-8")
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


RETRIAGE = {"kind": "re-triage", "note": "The diff touched session handling.", "from": "low", "to": "high"}


def test_with_no_logs_there_is_nothing_to_report(tmp_path: Path) -> None:
    summary = gather(tmp_path)
    assert summary["scope"] == "all" and summary["since"] is None
    assert summary["counts"]["runs"] == 0


def test_one_item_reads_only_that_items_records(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("a", "2026-12-01T00:00:00Z"), run_record("b", "2026-12-02T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-01T00:00:00Z", "REJECTED"), review("b", "2026-12-02T00:00:00Z")])
    summary = gather(tmp_path, "--item", "a")
    assert summary["scope"] == "item:a"
    assert [r["item_id"] for r in summary["runs"]] == ["a"]
    assert [e["item_id"] for e in summary["reviews"]] == ["a"]
    assert summary["counts"]["rounds"] == {"CODE_REVIEW": {"entries": 1, "rejected": 1}}


def test_across_items_starts_after_the_last_retrospective(tmp_path: Path) -> None:
    marker = {**run_record("all", "2026-12-02T00:00:00Z", risk=None), "skill": "running-retrospectives", "reviews": {}}
    write(tmp_path / ".run_records.jsonl", [run_record("old", "2026-12-01T00:00:00Z"), marker,
                                            run_record("new", "2026-12-03T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("old", "2026-12-01T00:00:00Z"), review("new", "2026-12-03T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["since"] == "2026-12-02T00:00:00Z"
    assert summary["counts"]["runs"] == 1
    assert summary["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1


def test_all_runs_ignores_the_marker(tmp_path: Path) -> None:
    marker = {**run_record("all", "2026-12-02T00:00:00Z", risk=None), "skill": "running-retrospectives", "reviews": {}}
    write(tmp_path / ".run_records.jsonl", [run_record("old", "2026-12-01T00:00:00Z"), marker])
    assert gather(tmp_path, "--all")["counts"]["runs"] == 1


def test_friction_is_counted_and_quoted(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [
        run_record("a", "2026-12-01T00:00:00Z", risk="high", friction=[RETRIAGE]),
        run_record("b", "2026-12-01T00:00:00Z"),
    ])
    counts = gather(tmp_path)["counts"]
    assert counts["friction"] == {"re-triage": 1}
    assert counts["runs_with_friction"] == 1
    notes = gather(tmp_path)["friction_notes"]
    assert notes == [{"item_id": "a", "skill": "build", "ts": "2026-12-01T00:00:00Z", **RETRIAGE}]


def test_overturned_risk_calls_are_counted_by_the_class_triage_first_gave(tmp_path: Path) -> None:
    lowered = {"kind": "re-triage", "note": "Owner confirmed no stored data.", "from": "medium", "to": "low"}
    write(tmp_path / ".run_records.jsonl", [
        run_record("a", "2026-12-01T00:00:00Z", risk="high", friction=[RETRIAGE]),
        run_record("b", "2026-12-01T00:00:00Z", risk="low"),
        run_record("c", "2026-12-01T00:00:00Z", risk="low", friction=[lowered]),
        run_record("d", "2026-12-01T00:00:00Z", risk=None),
    ])
    assert gather(tmp_path)["counts"]["overturned"] == {
        "low": {"items": 2, "raised": 1, "lowered": 0},
        "medium": {"items": 1, "raised": 0, "lowered": 1},
    }


def test_review_findings_are_split_by_model_and_class(tmp_path: Path) -> None:
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-01T00:00:00Z", "REJECTED"),
                                           review("a", "2026-12-01T01:00:00Z", round=2)])
    assert gather(tmp_path)["counts"]["by_reviewer"] == [
        {"phase": "CODE_REVIEW", "reviewer_model": "claude-opus-5-5", "risk_class": "low",
         "entries": 2, "rejected": 1, "findings": {"real-bug": 1}},
    ]


def test_older_entries_are_read_under_their_new_names(tmp_path: Path) -> None:
    old_plan_record = {"ts": "2026-10-01T00:00:00Z", "item_id": "p", "plan": "docs/plans/p.md", "tasks": 2,
                       "tiers": {}, "escalations": [], "attempts": {}, "tokens": {},
                       "findings": {"checkpoint": {"slip": 1}}, "plan_changes": [], "slips": []}
    old_review = {"timestamp": "2026-10-01T00:00:00Z", "bead_id": "p", "stage": "brainstorming",
                  "phase": "CROSS_MODEL_AUDIT", "status": "[REJECTED - SPEC HOLE]", "model": "gpt-5.4"}
    renamed = {**review("p", "2026-10-02T00:00:00Z"), "skill": "requesting-code-review"}
    write(tmp_path / ".run_records.jsonl", [old_plan_record])
    write(tmp_path / ".review_log.jsonl", [old_review, renamed, "{not json"])
    summary = gather(tmp_path, "--item", "p")
    [run] = summary["runs"]
    assert run["skill"] == "executing-plans" and run["triage"] is None and run["friction"] == []
    first, second = summary["reviews"]
    assert first["item_id"] == "p" and first["ts"] == "2026-10-01T00:00:00Z"
    assert first["skill"] == "specifying-work-items" and first["phase"] == "INDEPENDENT_AUDIT"
    assert first["verdict"] == "REJECTED" and first["reviewer_model"] == "gpt-5.4"
    assert second["skill"] == "reviewing-code"
    assert summary["legacy"] == {"runs": 1, "reviews": 2}
    assert summary["malformed"] == 1
    assert summary["counts"]["findings"] == {"checkpoint": {"slip": 1}}


def test_legacy_counts_cover_only_the_scope(tmp_path: Path) -> None:
    old = {"ts": "2026-10-01T00:00:00Z", "item_id": "other", "plan": "p.md", "tasks": 1, "tiers": {},
           "escalations": [], "attempts": {}, "tokens": {}, "findings": {}, "plan_changes": [], "slips": []}
    write(tmp_path / ".run_records.jsonl", [old, run_record("a", "2026-12-01T00:00:00Z")])
    assert gather(tmp_path, "--item", "a")["legacy"] == {"runs": 0, "reviews": 0}


def test_overturned_counts_an_item_once_from_its_first_call_to_its_last(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [
        run_record("a", "2026-12-01T00:00:00Z", risk="medium"),
        run_record("a", "2026-12-02T00:00:00Z", risk="high",
                   friction=[{"kind": "re-triage", "note": "x", "from": "medium", "to": "high"}]),
    ])
    assert gather(tmp_path)["counts"]["overturned"] == {"medium": {"items": 1, "raised": 1, "lowered": 0}}


def test_an_items_phase_session_records_sum_each_layer_once(tmp_path: Path) -> None:
    """#63 K2, AC15: spec, plan, execution and review-and-ship sessions each write a record for the same item.
    Each counts its own reviews, so the sums are exact: a record that repeated another's findings would show."""
    def entry(ts: str, phase: str, independence: str, kinds: list[str]) -> dict:
        return {**review("63-x", ts, "REJECTED" if kinds else "APPROVED"), "phase": phase,
                "independence": independence,
                "findings": [{"severity": "important", "kind": kind, "text": "x"} for kind in kinds]}

    plan = {"plan": "docs/plans/p.md", "tasks": 2, "tiers": {"sonnet": 2}, "escalations": [],
            "attempts": {"1": 1, "2": 2}, "plan_changes": ["task 2 split"], "slips": []}
    raised = [{"kind": "re-triage", "note": "x", "from": "medium", "to": "high"}]
    write(tmp_path / ".run_records.jsonl", [
        {**run_record("63-x", "2026-12-01T00:00:02Z", risk="medium"), "skill": "design",
         "reviews": {"SPEC_REVIEW": 1, "INDEPENDENT_AUDIT": 1},
         "findings": {"self-review": {"spec-hole": 1}, "spec-audit": {"spec-hole": 2}}},
        {**run_record("63-x", "2026-12-01T00:00:04Z", risk="high", friction=raised), "skill": "writing-plans",
         "reviews": {"PLAN_SELF_REVIEW": 1}, "findings": {"self-review": {"plan-hole": 1}}},
        {**run_record("63-x", "2026-12-01T00:00:06Z", risk="high", **plan), "skill": "executing-plans",
         "reviews": {"CHECKPOINT_REVIEW": 2}, "findings": {"checkpoint": {"weak-test": 1}}},
        {**run_record("63-x", "2026-12-01T00:00:08Z", risk="high"), "skill": "ship",
         "reviews": {"CODE_REVIEW": 1}, "findings": {"code-review": {"real-bug": 1}}},
        run_record("63-y", "2026-12-01T00:00:09Z", risk="low"),
    ])
    write(tmp_path / ".review_log.jsonl", [
        entry("2026-12-01T00:00:01Z", "SPEC_REVIEW", "self", ["spec-hole"]),
        entry("2026-12-01T00:00:01Z", "INDEPENDENT_AUDIT", "fresh-context", ["spec-hole", "spec-hole"]),
        entry("2026-12-01T00:00:03Z", "PLAN_SELF_REVIEW", "self", ["plan-hole"]),
        entry("2026-12-01T00:00:05Z", "CHECKPOINT_REVIEW", "fresh-context", ["weak-test"]),
        entry("2026-12-01T00:00:05Z", "CHECKPOINT_REVIEW", "fresh-context", []),
        entry("2026-12-01T00:00:07Z", "CODE_REVIEW", "fresh-context", ["real-bug"]),
    ])
    counts = gather(tmp_path, "--item", "63-x")["counts"]
    assert counts["runs"] == 4
    assert counts["findings"] == {"self-review": {"spec-hole": 1, "plan-hole": 1}, "spec-audit": {"spec-hole": 2},
                                  "checkpoint": {"weak-test": 1}, "code-review": {"real-bug": 1}}
    assert counts["overturned"] == {"medium": {"items": 1, "raised": 1, "lowered": 0}}
    assert counts["rounds"]["CHECKPOINT_REVIEW"] == {"entries": 2, "rejected": 1}


def test_the_first_re_triage_names_the_starting_class(tmp_path: Path) -> None:
    notes = [{"kind": "re-triage", "note": "x", "from": "low", "to": "medium"},
             {"kind": "re-triage", "note": "y", "from": "medium", "to": "high"}]
    write(tmp_path / ".run_records.jsonl", [run_record("a", "2026-12-01T00:00:00Z", risk="high", friction=notes)])
    assert gather(tmp_path)["counts"]["overturned"] == {"low": {"items": 1, "raised": 1, "lowered": 0}}


def marker(ts: str) -> dict:
    return {**run_record("all", ts, risk=None), "skill": "running-retrospectives", "reviews": {}}


def test_the_latest_marker_wins_and_runs_are_split_by_line(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker("2026-12-01T00:00:00Z"), run_record("a", "2026-12-01T12:00:00Z"),
                                            marker("2026-12-02T00:00:00Z"), run_record("b", "2026-12-02T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["since"] == "2026-12-02T00:00:00Z"
    assert summary["counts"]["runs"] == 1  # b, in the marker's second but after its line


def test_reviews_in_the_markers_second_are_kept(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker("2026-12-02T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-02T00:00:00Z")])
    assert gather(tmp_path)["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1


def test_an_item_ignores_the_marker(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("a", "2026-12-01T00:00:00Z"), marker("2026-12-02T00:00:00Z")])
    assert [r["item_id"] for r in gather(tmp_path, "--item", "a")["runs"]] == ["a"]


def test_fail_and_lower_case_rejections_count(tmp_path: Path) -> None:
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-01T00:00:00Z", "FAIL", phase="SURVIVABILITY"),
                                           {**review("a", "2026-12-01T00:00:00Z"), "verdict": "[rejected - x]"}])
    rounds = gather(tmp_path)["counts"]["rounds"]
    assert rounds["SURVIVABILITY"]["rejected"] == 1 and rounds["CODE_REVIEW"]["rejected"] == 1


def test_an_empty_item_is_refused(tmp_path: Path) -> None:
    result = subprocess.run([sys.executable, str(GATHER), "--item", " "], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 2


def test_odd_shaped_rows_are_counted_as_malformed(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [{**run_record("a", "2026-12-01T00:00:00Z"), "skill": ["x"]},
                                            {**run_record("b", "2026-12-01T00:00:00Z"), "findings": "x"},
                                            {**run_record("c", "2026-12-01T00:00:00Z"), "friction": [{"kind": ["x"]}]},
                                            run_record("d", "2026-12-01T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [{**review("a", "2026-12-01T00:00:00Z"), "phase": ["x"]},
                                           {**review("a", "2026-12-01T00:00:00Z"), "risk_class": ["x"]}])
    summary = gather(tmp_path)
    assert summary["counts"]["runs"] == 1
    assert summary["malformed"] == 5


def test_a_null_findings_list_is_read_as_empty(tmp_path: Path) -> None:
    write(tmp_path / ".review_log.jsonl", [{"ts": "2026-10-01", "bead_id": "a", "status": "approved",
                                            "phase": "CODE_REVIEW", "findings": None}])
    summary = gather(tmp_path)
    assert summary["malformed"] == 0 and summary["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1


def test_runs_with_no_item_id_are_each_their_own_item(tmp_path: Path) -> None:
    a = {k: v for k, v in run_record("x", "2026-12-01T00:00:00Z").items() if k != "item_id"}
    b = {k: v for k, v in run_record("x", "2026-12-01T00:00:00Z", risk="high", friction=[RETRIAGE]).items()
         if k != "item_id"}
    write(tmp_path / ".run_records.jsonl", [a, b])
    assert gather(tmp_path)["counts"]["overturned"] == {"low": {"items": 2, "raised": 1, "lowered": 0}}


# --- #106: a change's self-check counts as self-review, not as a plan's ----------------------------

def self_check(item: str, ts: str, phase: str = "CODE_SELF_REVIEW", skill: str = "reviewing-code") -> dict:
    return {"ts": ts, "item_id": item, "skill": skill, "phase": phase, "round": 1, "verdict": "PASS",
            "orchestrator": "opus", "reviewer_model": "claude-opus-5-5", "independence": "self", "findings": []}


def test_self_checks_count_in_the_self_review_layer(tmp_path: Path) -> None:
    write(tmp_path / ".review_log.jsonl", [self_check("a", "2026-12-01T00:00:00Z"), review("a", "2026-12-01T00:01:00Z"),
                                           self_check("a", "2026-12-01T00:02:00Z", phase="PLAN_SELF_REVIEW",
                                                      skill="writing-plans")])
    counts = gather(tmp_path, "--all")["counts"]
    assert counts["rounds"]["CODE_SELF_REVIEW"] == {"entries": 1, "rejected": 0}
    assert counts["layers"] == {"self-review": {"entries": 2, "rejected": 0},
                                "code-review": {"entries": 1, "rejected": 0}}


def test_an_old_self_check_logged_as_a_plan_self_review_is_read_as_one(tmp_path: Path) -> None:
    write(tmp_path / ".review_log.jsonl", [self_check("b2", "2026-12-07T00:00:00Z", phase="PLAN_SELF_REVIEW")])
    summary = gather(tmp_path, "--item", "b2")
    assert summary["reviews"][0]["phase"] == "CODE_SELF_REVIEW"
    assert summary["counts"]["rounds"] == {"CODE_SELF_REVIEW": {"entries": 1, "rejected": 0}}
    assert summary["legacy"]["reviews"] == 1


def test_gathers_layers_match_the_logging_cli() -> None:
    import importlib.util

    def load(path: str, name: str):
        spec = importlib.util.spec_from_file_location(name, Path(path).resolve())
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    cli = load("skills/recording-runs/scripts/review-log.py", "review_log_cli")
    layers = load(str(GATHER), "gather").LAYER_OF
    assert set(layers) == set(cli.PHASES)
    assert cli.OWNER_APPROVAL == load(str(GATHER), "gather").OWNER_APPROVAL
    assert cli.OWNER_APPROVAL not in layers
    assert {phase: layer for layer, phases in cli.LAYER_PHASES.items() for phase in phases} == layers


def marker_at(ts: str, runs: int, reviews: int) -> dict:
    return {**marker(ts), "cutoff": {"runs": runs, "reviews": reviews}}


def test_gather_prints_the_line_count_of_each_log(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("a", "2026-12-01T00:00:00Z"), run_record("b", "2026-12-01T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-01T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["cutoff"] == {"runs": 2, "reviews": 1} and "cutoff_ignored" not in summary
    assert gather(tmp_path, "--all")["cutoff"] == {"runs": 2, "reviews": 1}
    assert "cutoff" not in gather(tmp_path, "--item", "a")


def test_a_record_written_between_gather_and_marker_is_counted_next_time(tmp_path: Path) -> None:
    # The first retrospective gathered at 1 run line and 1 review line; "late" and its review came before its marker.
    write(tmp_path / ".run_records.jsonl", [run_record("early", "2026-12-01T00:00:00Z"),
                                            run_record("late", "2026-12-01T00:05:00Z"),
                                            marker_at("2026-12-01T00:10:00Z", 1, 1)])
    write(tmp_path / ".review_log.jsonl", [review("early", "2026-12-01T00:00:00Z"), review("late", "2026-12-01T00:05:00Z")])
    summary = gather(tmp_path)
    assert summary["counts"]["runs"] == 1  # late
    assert summary["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1  # late's review
    assert summary["cutoff"] == {"runs": 3, "reviews": 2}


def test_a_review_is_counted_by_one_retrospective_only(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 0, 1)])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-02T00:00:00Z")])  # same second as the marker
    assert gather(tmp_path)["counts"]["rounds"] == {}


def test_a_review_merged_later_with_an_older_ts_is_counted(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 0, 1)])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-01T00:00:00Z"), review("b", "2026-12-01T06:00:00Z")])
    assert gather(tmp_path)["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1


def test_cutoff_counts_blank_and_malformed_lines(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("a", "2026-12-01T00:00:00Z"), "", "not json"])
    assert gather(tmp_path)["cutoff"]["runs"] == 3


def test_cutoff_excludes_a_partial_last_line(tmp_path: Path) -> None:
    path = tmp_path / ".run_records.jsonl"
    path.write_text(json.dumps(run_record("a", "2026-12-01T00:00:00Z")) + "\n" + '{"ts": "2026-12-01', encoding="utf-8")
    assert gather(tmp_path)["cutoff"]["runs"] == 1


def test_an_unterminated_valid_line_is_counted_once(tmp_path: Path) -> None:
    path = tmp_path / ".run_records.jsonl"
    path.write_text(json.dumps(run_record("a", "2026-12-01T00:00:00Z")), encoding="utf-8")  # no newline
    first = gather(tmp_path)
    assert first["counts"]["runs"] == 0 and first["cutoff"]["runs"] == 0
    # The marker's append adds the missing newline first (review-log.py append_line), then the marker.
    path.write_text(path.read_text(encoding="utf-8") + "\n" + json.dumps(marker_at("2026-12-01T01:00:00Z", 0, 0)) + "\n",
                    encoding="utf-8")
    assert gather(tmp_path)["counts"]["runs"] == 1  # a, once


@pytest.mark.parametrize("cutoff", [{"runs": -1, "reviews": 0}, {"runs": True, "reviews": 0}, {"runs": 1}, "3",
                                    {"runs": "0", "reviews": 0}, {"runs": 0, "reviews": 0, "extra": 1}])
def test_a_malformed_cutoff_falls_back(tmp_path: Path, cutoff: object) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("old", "2026-12-01T00:00:00Z"),
                                            {**marker("2026-12-02T00:00:00Z"), "cutoff": cutoff},
                                            run_record("new", "2026-12-03T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("old", "2026-12-01T00:00:00Z"), review("new", "2026-12-03T00:00:00Z")])
    counts = gather(tmp_path)["counts"]
    assert counts["runs"] == 1 and counts["rounds"]["CODE_REVIEW"]["entries"] == 1  # A3 scoping


def test_a_runs_log_shorter_than_its_cutoff_falls_back(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 9, 0), run_record("b", "2026-12-03T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["cutoff_ignored"] == ["runs"]
    assert summary["counts"]["runs"] == 1  # after the marker's line, as before


def test_a_line_separator_inside_a_string_stays_one_line(tmp_path: Path) -> None:
    note = {"kind": "rejection", "note": "split\u2028here"}
    path = tmp_path / ".run_records.jsonl"
    path.write_text(json.dumps(run_record("a", "2026-12-01T00:00:00Z", friction=[note]), ensure_ascii=False) + "\n",
                    encoding="utf-8")
    summary = gather(tmp_path)
    assert summary["malformed"] == 0 and summary["counts"]["friction"] == {"rejection": 1}
    assert summary["cutoff"]["runs"] == 1


def test_a_log_shorter_than_its_cutoff_falls_back_and_says_so(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 1, 9), run_record("b", "2026-12-03T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("old", "2026-12-01T00:00:00Z"), review("new", "2026-12-03T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["cutoff_ignored"] == ["reviews"]
    assert summary["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1  # by the marker's ts, as before
    assert summary["counts"]["runs"] == 1  # runs used the cut-off: line 2 onwards


def test_an_unterminated_review_line_is_counted_once(tmp_path: Path) -> None:
    log = tmp_path / ".review_log.jsonl"
    log.write_text(json.dumps(review("a", "2026-12-01T00:00:00Z")), encoding="utf-8")  # no newline
    first = gather(tmp_path)
    assert first["counts"]["rounds"] == {} and first["cutoff"]["reviews"] == 0
    log.write_text(log.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-01T01:00:00Z", 0, 0)])
    assert gather(tmp_path)["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1  # a, once


def test_all_keeps_an_unterminated_last_line(tmp_path: Path) -> None:
    (tmp_path / ".run_records.jsonl").write_text(json.dumps(run_record("a", "2026-12-01T00:00:00Z")), encoding="utf-8")
    assert gather(tmp_path, "--all")["counts"]["runs"] == 1  # --all is the full read


def test_a_marker_with_no_time_and_no_cutoff_keeps_every_review(tmp_path: Path) -> None:
    no_time = {k: v for k, v in marker("2026-12-02T00:00:00Z").items() if k != "ts"}
    write(tmp_path / ".run_records.jsonl", [run_record("old", "2026-12-01T00:00:00Z"), no_time])
    write(tmp_path / ".review_log.jsonl", [review("old", "2026-12-01T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["since"] is None and summary["counts"]["runs"] == 0
    assert summary["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1  # no time to scope by: none is dropped


# --- #185: the tokens each line's `usage` holds, summed ----------------------------------------------

GOLDEN = REPO / "tests" / "fixtures" / "gather"


def golden_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository whose last commit added all but the first three lines of the fixture's logs."""
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):  # so that the commit ids in the golden output hold
        monkeypatch.setenv(name, "2026-12-01T00:00:00Z")
    repo = init(tmp_path / "repo", branch="main")
    for lines in (3, None):
        for name in ("run_records.jsonl", "review_log.jsonl"):
            kept = (GOLDEN / name).read_text(encoding="utf-8").split("\n")[:lines]
            (repo / f".{name}").write_text("\n".join(kept) + ("\n" if lines else ""), encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "log")
    return repo


@pytest.mark.parametrize("scope", ["", "--all", "--item a", "--change HEAD"])
def test_mnc6_logs_without_usage_read_as_before(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, scope: str) -> None:
    # golden.json is the output of gather.py as it was before #185. A failure here is a change to that output.
    golden = json.loads((GOLDEN / "golden.json").read_text(encoding="utf-8"))
    summary = gather(golden_repo(tmp_path, monkeypatch), *scope.split())
    summary.pop("usage", None)
    assert json.dumps(summary, indent=2) == json.dumps(golden[scope], indent=2)  # the order of the keys too


SESSION = "0123456789ab"


def at(minute: int) -> str:
    return f"2026-12-01T00:{minute:02}:00.000Z"


def counts(n: int) -> dict:
    return {"input": n, "output": 10 * n, "cache_read": 100 * n, "cache_write": 1000 * n}


def used(start: int | None, end: int, n: int = 0, subagents: list[tuple[str, dict]] | None = None,
         session: str = SESSION) -> dict:
    """The `usage` of a line that covers those minutes, with n tokens on the main thread and none when n is 0."""
    return {"session": session, "from": None if start is None else at(start), "through": at(end),
            "main": {"opus": counts(n)} if n else {},
            "subagents": [{"agent_type": name, "models": models} for name, models in subagents or []]}


def entry(item: str, usage: dict, **extra: object) -> dict:
    return {**review(item, "2026-12-01T01:00:00Z", usage=usage), **extra}


def record(item: str, usage: dict) -> dict:
    return run_record(item, "2026-12-01T01:00:00Z", usage=usage)


def usage_of(tmp_path: Path, *args: str, reviews: list[object] = (), runs: list[object] = ()) -> dict:
    """What gather.py makes of these two logs' `usage`, across everything unless args name a scope."""
    write(tmp_path / ".review_log.jsonl", list(reviews))
    write(tmp_path / ".run_records.jsonl", list(runs))
    return gather(tmp_path, *(args or ["--all"]))["usage"]


def totals(usage: dict) -> dict[str, int]:
    """Each item's tokens on the main thread's model, as the n of used()."""
    return {item: row["tokens"].get("opus", counts(0))["input"] for item, row in usage["items"].items()}


def left_out(usage: dict) -> list[tuple[str, int]]:
    return [(line["log"], line["line"]) for line in usage["overlaps"]]


def test_usage_is_summed_per_item_phase_and_agent_type(tmp_path: Path) -> None:  # AC9
    usage = usage_of(
        tmp_path, "--item", "X",
        reviews=[entry("X", used(None, 1, 1, [("fork", {"opus": counts(2)})]), phase="SPEC_REVIEW"),
                 entry("Y", used(1, 2, 7)),
                 entry("X", used(2, 3, 3, [("code-reviewer", {"opus": counts(4), "sonnet": counts(5)}),
                                           ("code-reviewer", {"sonnet": counts(1)}), ("fork", {"opus": counts(9)})]),
                       phase="CHECKPOINT_REVIEW"),
                 entry("X", used(3, 4, 1), phase="CHECKPOINT_REVIEW")],
        runs=[record("X", used(4, 5, 6, [("Explore", {"sonnet": counts(2)})])),
              run_record("X", "2026-12-01T01:00:00Z"), record("X", used(5, 6, 2))])
    assert usage == {
        "items": {"X": {"tokens": {"opus": counts(28), "sonnet": counts(8)}, "no_usage": 1, "malformed": 0}},
        "phases": {
            "SPEC_REVIEW": {"main": {"opus": counts(1)}, "subagents": {"fork": {"opus": counts(2)}}},
            "CHECKPOINT_REVIEW": {
                "main": {"opus": counts(4)},
                "subagents": {"code-reviewer": {"opus": counts(4), "sonnet": counts(6)}, "fork": {"opus": counts(9)}}},
        },
        "records": {"main": {"opus": counts(8)}, "subagents": {"Explore": {"sonnet": counts(2)}}},
        "no_usage": 1, "malformed": 0, "duplicates": 0, "overlaps": [],
    }


def test_usage_logged_under_an_old_phase_name_is_summed_under_the_current_one(tmp_path: Path) -> None:
    # review-log.py append still accepts this pair (#106), so a line with `usage` can have it.
    usage = usage_of(tmp_path, reviews=[entry("X", used(None, 1, 1), skill="reviewing-code", phase="PLAN_SELF_REVIEW")])
    assert usage["phases"] == {"CODE_SELF_REVIEW": {"main": {"opus": counts(1)}, "subagents": {}}}


def test_unknown_tokens_never_read_as_zero(tmp_path: Path) -> None:
    usage = usage_of(tmp_path, reviews=[review("unknown-only", "2026-12-01T00:00:00Z"), entry("zero", used(3, 3))],
                     runs=[run_record("zero", "2026-12-01T00:00:00Z"), run_record("zero", "2026-12-01T00:01:00Z")])
    assert usage["items"] == {"zero": {"tokens": {}, "no_usage": 2, "malformed": 0}}  # a true zero is there
    assert usage["phases"] == {"CODE_REVIEW": {"main": {}, "subagents": {}}} and usage["records"] is None
    assert usage["no_usage"] == 3


def test_a_line_with_no_item_or_phase_and_a_retrospectives_marker_are_summed(tmp_path: Path) -> None:
    usage = usage_of(tmp_path, reviews=[entry(None, used(None, 1, 1), phase=None)],
                     runs=[{**marker("2026-12-01T00:00:00Z"), "usage": used(1, 2, 2)}])
    assert totals(usage) == {"unknown": 1, "all": 2} and list(usage["phases"]) == ["unknown"]


def test_the_same_line_twice_is_counted_once(tmp_path: Path) -> None:  # AC13
    line, plain = json.dumps(entry("X", used(1, 2, 5))), json.dumps(review("X", "2026-12-01T00:00:00Z"))
    log = tmp_path / ".review_log.jsonl"
    log.write_bytes(f"{line}\n{plain}\n{line}\r\n{plain}\n".encode())
    usage = gather(tmp_path, "--item", "X")["usage"]
    assert totals(usage) == {"X": 5} and usage["phases"]["CODE_REVIEW"]["main"] == {"opus": counts(5)}
    assert usage["duplicates"] == 2 and usage["no_usage"] == 1 and usage["overlaps"] == []


def test_two_single_points_at_one_time_both_count(tmp_path: Path) -> None:  # AC23
    usage = usage_of(tmp_path, reviews=[entry("X", used(2, 2)), entry("X", used(2, 2, 5))], runs=[record("X", used(2, 2, 1))])
    assert totals(usage) == {"X": 6} and usage["duplicates"] == 0 and usage["overlaps"] == []


def test_lines_are_compared_as_written(tmp_path: Path) -> None:
    # The same once read under current names; a hand-made log is the only place both could be.
    late = entry("X", used(2, 2, 5), skill="reviewing-code")
    usage = usage_of(tmp_path, reviews=[late, {**late, "skill": "requesting-code-review"}])
    assert totals(usage) == {"X": 10} and usage["duplicates"] == 0


@pytest.mark.parametrize("second_log", ["reviews", "runs"])
@pytest.mark.parametrize(("scope", "expected", "listed"), [
    (("--item", "first"), {"first": 5}, False), (("--item", "second"), {"second": 1}, True),
    (("--all",), {"first": 5, "second": 1}, True)])
def test_the_later_of_two_overlapping_windows_is_left_out(tmp_path: Path, second_log: str, scope: tuple[str, ...],
                                                          expected: dict, listed: bool) -> None:  # AC14
    second = {"reviews": entry, "runs": record}[second_log]("second", used(2, 6, 7))
    rows = {"reviews": [entry("first", used(1, 4, 5)), entry("second", used(6, 7, 1))], "runs": []}
    rows[second_log].append(second)
    usage = usage_of(tmp_path, *scope, **rows)
    assert totals(usage) == expected
    assert usage["overlaps"] == ([{"log": second_log, "line": len(rows[second_log]), "item_id": "second",
                                   "session": SESSION, "from": at(2), "through": at(6)}] if listed else [])
    assert usage["no_usage"] == usage["malformed"] == usage["duplicates"] == 0  # its tokens are known, so only listed


@pytest.mark.parametrize("point_first", [True, False])
@pytest.mark.parametrize(("start", "point", "overlaps"), [(1, 1, False), (1, 2, True), (1, 3, False), (None, 2, True)])
def test_a_single_point_overlaps_only_a_window_it_is_strictly_inside(
        tmp_path: Path, start: int | None, point: int, overlaps: bool, point_first: bool) -> None:  # AC24
    lines = [entry("window", used(start, 3, 5)), entry("point", used(point, point, 2))]
    usage = usage_of(tmp_path, reviews=lines[::-1] if point_first else lines)
    assert totals(usage) == ({"window": 5} if overlaps else {"window": 5, "point": 2})
    assert left_out(usage) == ([("reviews", 1 if point_first else 2)] if overlaps else [])


def test_windows_that_share_only_an_endpoint_both_count(tmp_path: Path) -> None:
    usage = usage_of(tmp_path, reviews=[entry("b", used(2, 3, 2)), entry("a", used(None, 2, 1))])
    assert totals(usage) == {"b": 2, "a": 1} and usage["overlaps"] == []


def test_a_line_left_out_pushes_out_no_other(tmp_path: Path) -> None:
    # b overlaps a, and c overlaps only b. d overlaps a, though b lies between them.
    usage = usage_of(tmp_path, reviews=[entry("c", used(5, 8, 1)), entry("b", used(2, 6, 1)), entry("a", used(1, 5, 1)),
                                        entry("d", used(4, 5, 1))])
    assert totals(usage) == {"c": 1, "a": 1} and left_out(usage) == [("reviews", 2), ("reviews", 4)]


def test_a_single_point_counted_in_between_hides_no_overlap(tmp_path: Path) -> None:
    usage = usage_of(tmp_path, reviews=[entry("a", used(1, 4, 1)), entry("point", used(1, 1, 2)), entry("b", used(2, 6, 4))])
    assert totals(usage) == {"a": 1, "point": 2} and left_out(usage) == [("reviews", 3)]


def test_sessions_do_not_overlap_each_other(tmp_path: Path) -> None:
    other = "ba9876543210"
    usage = usage_of(tmp_path, reviews=[entry("a", used(None, 4, 1)), entry("b", used(None, 3, 2, session=other)),
                                        entry("b", used(3, 6, 4, session=other)), entry("a", used(4, 5, 8)),
                                        entry("c", used(2, 5, 16, session=other))])
    assert totals(usage) == {"a": 9, "b": 6} and left_out(usage) == [("reviews", 5)]


EARLY, LATE = "2026-12-01T01:00:00Z", "2026-12-01T02:00:00+00:00"


@pytest.mark.parametrize(("loser", "winner"), [
    (entry("loser", used(1, 9, 1)), entry("winner", used(None, 2, 1))),  # null starts before every time
    (entry("loser", used(1, 3, 1), ts=EARLY), entry("winner", used(1, 4, 1), ts=LATE)),  # then the later end
    (entry("loser", used(None, 3, 1), ts=EARLY), entry("winner", used(None, 4, 1), ts=LATE)),  # as after a lost cursor
    (entry("loser", used(1, 3, 1), ts=LATE), entry("winner", used(1, 3, 1), ts=EARLY)),  # then the earlier ts
    (entry("loser", used(1, 3, 1), ts=None), entry("winner", used(1, 3, 1), ts=LATE)),  # an unreadable ts is last
], ids=["null start", "later end", "later end of two null starts", "earlier ts", "no ts"])
def test_ties_between_overlapping_windows(tmp_path: Path, loser: dict, winner: dict) -> None:
    usage = usage_of(tmp_path, reviews=[loser, winner])
    assert totals(usage) == {"winner": 1} and left_out(usage) == [("reviews", 1)]


def test_the_last_tie_goes_to_the_first_line_and_to_a_review_entry_before_a_record(tmp_path: Path) -> None:
    same = used(1, 3, 1)
    usage = usage_of(tmp_path, reviews=[entry("first", same), entry("second", same)], runs=[record("record", same)])
    assert totals(usage) == {"first": 1} and left_out(usage) == [("reviews", 2), ("runs", 1)]


def changed(change: dict, usage: dict | None = None) -> dict:
    return {**(usage or used(1, 9, 5, [("fork", {"opus": counts(1)})])), **change}


@pytest.mark.parametrize("usage", [
    None, 7, [], {}, {k: v for k, v in changed({}).items() if k != "through"},
    {k: v for k, v in changed({}).items() if k != "from"}, changed({"through": None}), changed({"through": "2026-12-01"}),
    changed({"from": "2026-02-31T00:00:00Z"}), changed({"from": at(10)}), changed({"session": 7}),
    changed({"main": None}), changed({"main": {"opus": 5}}), changed({"main": {"o\npus": counts(1)}}),
    changed({"main": {"opus": {"input": 1, "output": 1, "cache_read": 1}}}),
    *(changed({"main": {"opus": {**counts(1), "output": bad}}}) for bad in (-1, 1.5, True, "1", None)),
    changed({"subagents": None}), changed({"subagents": ["fork"]}), changed({"subagents": [{"models": {}}]}),
    changed({"subagents": [{"agent_type": 7, "models": {}}]}),
    changed({"subagents": [{"agent_type": "fork", "models": {"opus": {**counts(1), "input": -1}}}]}),
])
def test_a_damaged_usage_is_counted_as_malformed_and_never_used(tmp_path: Path, usage: object) -> None:
    damaged = entry("X", usage)  # were it whole, its window would push out the next line's
    report = usage_of(tmp_path, reviews=[damaged, entry("X", used(3, 4, 2)), entry("Y", used(4, 5, 1))])
    assert report["items"] == {"X": {"tokens": {"opus": counts(2)}, "no_usage": 0, "malformed": 1},
                               "Y": {"tokens": {"opus": counts(1)}, "no_usage": 0, "malformed": 0}}
    assert report["malformed"] == 1 and report["no_usage"] == 0 and report["overlaps"] == []


def test_an_item_with_no_line_that_counts_is_not_there(tmp_path: Path) -> None:
    # What cost is fitted from: an item that is there with no tokens would read as free.
    usage = usage_of(tmp_path, reviews=[entry("damaged", {}), entry("whole", used(1, 4, 5)), entry("left out", used(2, 3, 1))])
    assert list(usage["items"]) == ["whole"] and usage["malformed"] == 1


def test_a_row_the_counts_leave_out_pushes_out_no_line(tmp_path: Path) -> None:
    write(tmp_path / ".review_log.jsonl", [entry("X", used(1, 9, 5), phase=["odd"]), entry("X", used(3, 4, 2)),
                                           '{"n": ' + "1" * 5000 + "}", "[" * 100_000])
    summary = gather(tmp_path, "--all")
    assert totals(summary["usage"]) == {"X": 2} and summary["usage"]["overlaps"] == []
    assert summary["malformed"] == 3


def test_a_line_before_the_cutoff_still_counts_against_one_after_it(tmp_path: Path) -> None:
    again = entry("Y", used(7, 8, 3))
    write(tmp_path / ".review_log.jsonl", [entry("X", used(1, 4, 5)), again, entry("X", used(3, 6, 7)), again,
                                           entry("X", used(6, 7, 1))])
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-01T01:00:00Z", 0, 2)])
    usage = gather(tmp_path)["usage"]
    assert totals(usage) == {"X": 1} and usage["duplicates"] == 1 and left_out(usage) == [("reviews", 3)]


def test_a_last_line_still_being_written_is_summed_by_the_next_retrospective(tmp_path: Path) -> None:
    done, unfinished = json.dumps(entry("X", used(1, 2, 5))), json.dumps(entry("X", used(2, 3, 1)))
    (tmp_path / ".review_log.jsonl").write_text(f"{done}\n{unfinished}", encoding="utf-8")
    assert totals(gather(tmp_path)["usage"]) == {"X": 5}  # the cut-off lies before it
    assert totals(gather(tmp_path, "--all")["usage"]) == {"X": 6}


def test_the_rows_are_printed_without_usage(tmp_path: Path) -> None:
    write(tmp_path / ".review_log.jsonl", [entry("X", used(None, 1, 1)), entry("X", {"damaged": True})])
    write(tmp_path / ".run_records.jsonl", [record("X", used(1, 2, 1))])
    summary = gather(tmp_path, "--item", "X")
    assert len(summary["reviews"]) == 2 and len(summary["runs"]) == 1
    assert not any("usage" in row for row in [*summary["reviews"], *summary["runs"]])


def change_of(tmp_path: Path, base: dict[str, list], added: dict[str, list]) -> dict:
    """gather.py --change on a commit that adds lines after, or for `top` before, those already in the logs."""
    repo = init(tmp_path / "repo", branch="main")
    write(repo / ".review_log.jsonl", base.get("reviews", []))
    write(repo / ".run_records.jsonl", base.get("runs", []))
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    write(repo / ".review_log.jsonl", [*added.get("top", []), *base.get("reviews", []), *added.get("reviews", [])])
    write(repo / ".run_records.jsonl", [*base.get("runs", []), *added.get("runs", [])])
    git(repo, "commit", "-qam", "change")
    write(repo / ".review_log.jsonl", [])  # the change is read from its commit, not the working tree
    return gather(repo, "--change", "HEAD")


def test_a_changes_line_that_overlaps_one_on_the_base_is_left_out(tmp_path: Path) -> None:  # R7
    summary = change_of(
        tmp_path,
        {"reviews": ["not json", entry("base", used(1, 4, 5)), entry("bad", {**used(5, 9, 1), "main": None})],
         "runs": [record("base", used(7, 9, 5))]},
        {"reviews": [entry("X", used(2, 5, 7)), entry("X", used(5, 6, 1)), entry("X", used(8, 11, 4))],
         "runs": [record("X", used(3, 5, 9)), record("X", used(6, 7, 2))]})
    assert totals(summary["usage"]) == {"X": 3}
    assert left_out(summary["usage"]) == [("reviews", 4), ("reviews", 6), ("runs", 2)]
    assert summary["usage"]["malformed"] == 0  # the damaged line is the base's
    assert not any("usage" in row for row in [*summary["reviews"], *summary["runs"]])


def test_a_changes_logs_are_read_at_its_own_head(tmp_path: Path) -> None:
    summary = change_of(tmp_path, {"reviews": [entry("base", used(1, 4, 5))]},
                        {"reviews": [entry("X", used(2, 5, 7)), entry("X", used(5, 6, 1))]})
    repo, change = tmp_path / "repo", summary["change"]["head"]
    write(repo / ".review_log.jsonl", [entry("later", used(6, 7, 9))])  # as after the logs were pruned
    git(repo, "commit", "-qam", "later")
    for spec in (change, f"{change}^...{change}"):
        usage = gather(repo, "--change", spec)["usage"]
        assert usage == summary["usage"] and totals(usage) == {"X": 1} and left_out(usage) == [("reviews", 2)]


def test_a_changes_line_already_on_the_base_is_counted_there(tmp_path: Path) -> None:
    again, new = entry("X", used(1, 2, 5)), entry("X", used(2, 3, 1))
    usage = change_of(tmp_path, {"reviews": [again]}, {"top": [again], "reviews": [new, new]})["usage"]
    assert totals(usage) == {"X": 1} and usage["duplicates"] == 2 and usage["overlaps"] == []


def test_a_carriage_return_makes_no_new_line_of_a_changes_line(tmp_path: Path) -> None:
    repo = init(tmp_path / "repo", branch="main")
    again, new = json.dumps(entry("X", used(1, 2, 5))), json.dumps(entry("X", used(2, 3, 1)))
    for text in (f"{again}\r\n", f"{again}\r\n{again}\n{new}\r\n"):
        (repo / ".review_log.jsonl").write_bytes(text.encode())
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "log")
    usage = gather(repo, "--change", "HEAD")["usage"]
    assert totals(usage) == {"X": 1} and usage["duplicates"] == 1


@pytest.mark.parametrize(("place", "expected"), [("top", {"X": 2}), ("reviews", {})])
def test_a_tie_between_a_change_and_its_base_goes_by_the_line(tmp_path: Path, place: str, expected: dict) -> None:
    usage = change_of(tmp_path, {"reviews": [entry("base", used(1, 3, 1))]}, {place: [entry("X", used(1, 3, 2))]})["usage"]
    assert totals(usage) == expected and len(usage["overlaps"]) == 1 - len(expected)


def test_usage_is_read_in_the_log_folder(tmp_path: Path) -> None:
    main = init(tmp_path / "main", branch="main")
    git(main, "worktree", "add", "-q", str(tmp_path / "tree"), "-b", "feat")
    (tmp_path / "tree" / ".claude").mkdir()
    (tmp_path / "tree" / CONFIG).write_text('{"run_logs": "main-checkout"}', encoding="utf-8")
    write(main / ".review_log.jsonl", [entry("X", used(1, 3, 1)), entry("X", used(2, 4, 2))])
    usage = gather(tmp_path / "tree", "--item", "X")["usage"]
    assert totals(usage) == {"X": 1} and left_out(usage) == [("reviews", 2)]


def test_gather_reads_usage_as_the_logging_cli_writes_it() -> None:
    skills = REPO / "skills"
    writer = load(skills / "recording-runs" / "scripts" / "session_usage.py", "session_usage_185")
    reader = load(GATHER, "gather_185")
    assert reader.COUNTS == tuple(writer.COUNTS)
    for time in (at(1), "2026-12-01T00:01:00Z", "2026-12-01T00:01:00.123456+05:30", "2026-12-01T00:01:00.12Z",
                 "2026-02-31T00:00:00Z", "2026-12-01 00:01:00Z", "2026-12-01T00:01:00", None):
        moment = writer.when(time)
        assert reader.when(time) == (moment and moment.timestamp()), time
    for label in ("claude-x[1m]", "", "x" * 100, "x" * 101, "two\nlines", None):
        assert reader.is_label(label) == writer.is_label(label), label


def test_the_sums_of_a_sessions_lines_equal_its_transcript(tmp_path: Path, transcripts: Transcripts) -> None:  # noqa: F811
    """Transcript, logging CLI and gather.py together: each message is in the sums once, on the item it was logged for."""
    logs = tmp_path / "logs"
    logs.mkdir()

    def log(write_line, item: str) -> None:
        result = write_line(logs, item)
        assert (result.returncode, result.stderr) == (0, "")

    copied = message("m1", 5, (1, 10, 100, 1000))
    transcripts.say(copied, copied)  # one message over two lines, and a fork's copy of it
    transcripts.agent("a", "fork", copied, message("s1", 6, (2, 20, 200, 2000)))
    log(append, "X")
    log(run_record_cli, "X")  # nothing new
    transcripts.agent("a", "fork", message("s2", 3, (4, 40, 400, 4000)))  # it reached its file late
    log(append, "Y")
    transcripts.say(message("m2", 10, (8, 80, 800, 8000)))
    log(run_record_cli, "Y")
    transcripts.cursor.unlink()
    transcripts.say(message("m3", 20, (16, 160, 1600, 16000)))
    log(append, "X")
    transcripts.agent("b", "auditor", message("s3", 15, (32, 320, 3200, 32000)))  # late again, after the cursor's return
    log(run_record_cli, "X")

    def tokens(n: int) -> dict:
        return {"claude-main-1": counts(n)}

    expected = {
        "items": {"X": {"tokens": tokens(1 + 2 + 16 + 32), "no_usage": 0, "malformed": 0},
                  "Y": {"tokens": tokens(4 + 8), "no_usage": 0, "malformed": 0}},
        "phases": {"CODE_SELF_REVIEW": {"main": tokens(1 + 16), "subagents": {"fork": tokens(2 + 4)}}},
        "records": {"main": tokens(8), "subagents": {"auditor": tokens(32)}},
        "no_usage": 0, "malformed": 0, "duplicates": 0, "overlaps": [],
    }
    assert gather(logs, "--all")["usage"] == expected
    for name in (".review_log.jsonl", ".run_records.jsonl"):  # as after a union merge
        (logs / name).write_bytes((logs / name).read_bytes() * 2)
    assert gather(logs, "--all")["usage"] == {**expected, "duplicates": 6}


def test_item_scope_still_reads_an_item_named_all(tmp_path: Path) -> None:
    runs = tmp_path / ".run_records.jsonl"
    runs.write_text(json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "all", "skill": "build",
                                "triage": {"size": "small", "risk_class": "low"}, "reviews": {}, "findings": {},
                                "tokens": {}, "friction": []}) + "\n", encoding="utf-8")
    (tmp_path / ".review_log.jsonl").write_text("", encoding="utf-8")
    result = subprocess.run([sys.executable, str(GATHER), "--item", "all", "--runs", str(runs),
                             "--log", str(tmp_path / ".review_log.jsonl")], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["counts"]["runs"] == 1
