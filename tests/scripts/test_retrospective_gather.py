"""running-retrospectives' gather script (design §11, #6): what it reads and what it counts."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from log_support import REPO, git, init, isolated  # noqa: F401 (autouse isolation)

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
