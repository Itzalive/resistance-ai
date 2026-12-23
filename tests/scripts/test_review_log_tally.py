"""`review-log.py tally`: what a phase session's run record counts (#63 rule 13, K2, R2, A3).

Each session's lines carry `usage.session`, a hash of its id (#185 D24). The fixture transcript makes `SID` this
session; `OTHER` is another session whose lines reached the same log, on this branch or by a pull.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from log_support import CLI, isolated  # noqa: F401 (autouse)
from test_session_usage import SHORT_HASH, Transcripts, transcripts  # noqa: F401 (transcripts is a fixture)

OTHER = hashlib.sha256(b"another-session").hexdigest()[:12]
ITEM = "63-x"


def ts(second: int) -> str:
    return f"2026-12-22T10:00:{second:02d}Z"


def usage(session: str) -> dict:
    return {"session": session, "from": None, "through": "2026-12-22T10:00:00.250Z", "main": {}, "subagents": []}


def entry(second: int, phase: str, round_: int = 1, session: str | None = SHORT_HASH, item: str = ITEM,
          kinds: tuple[str, ...] = ()) -> dict:
    row = {"ts": ts(second), "item_id": item, "skill": "reviewing-code", "phase": phase, "round": round_,
           "verdict": "REJECTED" if kinds else "APPROVED", "orchestrator": "m", "reviewer_model": "m",
           "independence": "self" if phase.endswith("SELF_REVIEW") else "fresh-context",
           "findings": [{"severity": "important", "kind": kind, "text": "x"} for kind in kinds]}
    if session is not None:
        row["usage"] = usage(session)
    return row


def record(second: int, session: str = SHORT_HASH, item: str = ITEM) -> dict:
    return {"ts": ts(second), "item_id": item, "skill": "build", "triage": None, "reviews": {}, "findings": {},
            "tokens": {}, "friction": [], "usage": usage(session)}


def write(path: Path, rows: list[object]) -> None:
    path.write_text("".join((row if isinstance(row, str) else json.dumps(row)) + "\n" for row in rows),
                    encoding="utf-8")


def tally(tmp_path: Path, reviews: list[object], runs: list[object] = ()) -> tuple[dict, str]:
    write(tmp_path / ".review_log.jsonl", reviews)
    write(tmp_path / ".run_records.jsonl", list(runs))
    before = {name: (tmp_path / name).read_bytes() for name in (".review_log.jsonl", ".run_records.jsonl")}
    result = subprocess.run([sys.executable, str(CLI), "tally", "--item", ITEM], cwd=tmp_path, capture_output=True,
                            text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    assert {name: (tmp_path / name).read_bytes() for name in before} == before  # it writes nothing
    return json.loads(result.stdout), result.stderr


def test_it_counts_only_this_sessions_entries(tmp_path: Path, transcripts: Transcripts) -> None:
    reviews = [entry(1, "SPEC_REVIEW", kinds=("spec-hole",)),
               entry(2, "PLAN_SELF_REVIEW", session=OTHER, kinds=("plan-hole",)),
               entry(3, "SPEC_REVIEW", 2),
               entry(4, "CODE_REVIEW", session=OTHER, kinds=("real-bug",)),
               entry(5, "INDEPENDENT_AUDIT", kinds=("spec-hole", "wording"))]
    found, stderr = tally(tmp_path, reviews)
    assert found == {"session": SHORT_HASH, "reviews": {"SPEC_REVIEW": 2, "INDEPENDENT_AUDIT": 1},
                     "findings": {"self-review": {"spec-hole": 1}, "spec-audit": {"spec-hole": 1, "wording": 1}},
                     "no_usage": []}
    assert stderr == ""


def test_it_counts_only_what_followed_its_own_last_record(tmp_path: Path, transcripts: Transcripts) -> None:
    reviews = [entry(1, "CHECKPOINT_REVIEW", kinds=("weak-test",)),
               entry(3, "CHECKPOINT_REVIEW", 2, kinds=("slip",)),
               entry(5, "CODE_REVIEW", kinds=("real-bug",)),
               entry(7, "CODE_SELF_REVIEW")]
    # The other session's later record (an amendment's, pulled in) doesn't move this session's start (K2).
    runs = [record(2), record(4), record(6, session=OTHER), record(4, item="63-y")]
    found, _ = tally(tmp_path, reviews, runs)
    assert found["reviews"] == {"CODE_REVIEW": 1, "CODE_SELF_REVIEW": 1}
    assert found["findings"] == {"code-review": {"real-bug": 1}}


def test_its_record_for_another_item_does_not_move_the_start(tmp_path: Path, transcripts: Transcripts) -> None:
    """A session that wrote a record for another item after this item's entries still counts them."""
    found, _ = tally(tmp_path, [entry(1, "CODE_REVIEW", kinds=("real-bug",)), entry(3, "CODE_SELF_REVIEW")],
                     [record(2, item="63-y")])
    assert found["reviews"] == {"CODE_REVIEW": 1, "CODE_SELF_REVIEW": 1}
    assert found["findings"] == {"code-review": {"real-bug": 1}}


def test_an_entry_in_the_records_second_came_before_it(tmp_path: Path, transcripts: Transcripts) -> None:
    found, _ = tally(tmp_path, [entry(2, "CODE_REVIEW"), entry(3, "CODE_SELF_REVIEW")], [record(2)])
    assert found["reviews"] == {"CODE_SELF_REVIEW": 1}


def test_reviews_are_the_highest_round_not_the_entry_count(tmp_path: Path, transcripts: Transcripts) -> None:
    reviews = [entry(1, "CHECKPOINT_REVIEW"), entry(2, "CHECKPOINT_REVIEW", 2, kinds=("weak-test",)),
               entry(3, "CHECKPOINT_REVIEW"), entry(4, "CHECKPOINT_REVIEW")]
    found, _ = tally(tmp_path, reviews)
    assert found["reviews"] == {"CHECKPOINT_REVIEW": 2}
    assert found["findings"] == {"checkpoint": {"weak-test": 1}}


def test_findings_go_to_the_layer_run_record_maps_each_phase_to(tmp_path: Path, transcripts: Transcripts) -> None:
    phases = {"EPIC_REVIEW": "self-review", "SPEC_REVIEW": "self-review", "PLAN_SELF_REVIEW": "self-review",
              "CODE_SELF_REVIEW": "self-review", "INDEPENDENT_AUDIT": "spec-audit", "PLAN_REVIEW": "plan-review",
              "CHECKPOINT_REVIEW": "checkpoint", "CODE_REVIEW": "code-review", "SURVIVABILITY": "survivability"}
    found, _ = tally(tmp_path, [entry(n, phase, kinds=("slip",)) for n, phase in enumerate(phases, 1)])
    assert found["findings"] == {layer: {"slip": n} for layer, n in Counter(phases.values()).items()}


def test_an_entry_without_usage_is_listed_never_counted(tmp_path: Path, transcripts: Transcripts) -> None:
    reviews = [entry(1, "CODE_REVIEW", session=None),  # before this session's record: an earlier record's
               "not json",
               entry(3, "CODE_REVIEW", 2, session=None, kinds=("real-bug",)),
               entry(4, "CODE_SELF_REVIEW"),
               entry(5, "SPEC_REVIEW", session=None, item="63-y")]
    found, _ = tally(tmp_path, reviews, [record(2)])
    assert found == {"session": SHORT_HASH, "reviews": {"CODE_SELF_REVIEW": 1}, "findings": {}, "no_usage": [3]}


def test_a_record_without_usage_is_named_in_a_warning(tmp_path: Path, transcripts: Transcripts) -> None:
    """It may be this session's own last record, which would move the start; the session's context says."""
    unknown, other_item = record(2), record(2, item="63-y")
    del unknown["usage"], other_item["usage"]
    found, stderr = tally(tmp_path, [entry(1, "CODE_REVIEW")], [other_item, unknown])
    assert found["reviews"] == {"CODE_REVIEW": 1}
    assert "run records with no usage" in stderr and "line 2)" in stderr


def test_an_entry_of_another_shape_does_not_stop_the_count(tmp_path: Path, transcripts: Transcripts) -> None:
    odd_phase, odd_findings = entry(1, "CODE_REVIEW"), entry(2, "SPEC_REVIEW")
    odd_phase["phase"], odd_findings["findings"] = ["CODE_REVIEW"], 3
    found, _ = tally(tmp_path, [odd_phase, odd_findings, entry(3, "CODE_SELF_REVIEW", kinds=("slip",))])
    assert found["reviews"] == {"SPEC_REVIEW": 1, "CODE_SELF_REVIEW": 1}
    assert found["findings"] == {"self-review": {"slip": 1}}


def test_another_items_entries_are_ignored(tmp_path: Path, transcripts: Transcripts) -> None:
    found, _ = tally(tmp_path, [entry(1, "CODE_REVIEW", item="63-y", kinds=("real-bug",)), entry(2, "PLAN_REVIEW")])
    assert found["reviews"] == {"PLAN_REVIEW": 1} and found["findings"] == {}


def test_an_unreadable_transcript_lists_every_entry_of_the_item(tmp_path: Path, transcripts: Transcripts) -> None:
    transcripts.main.unlink()
    reviews = [entry(1, "CODE_REVIEW"), entry(2, "CODE_REVIEW", item="63-y"), entry(3, "SPEC_REVIEW", session=OTHER),
               entry(4, "CODE_SELF_REVIEW", session=None)]
    found, stderr = tally(tmp_path, reviews, [record(5)])
    assert found == {"session": None, "reviews": {}, "findings": {}, "no_usage": [1, 3, 4]}
    assert "every entry of the item is listed in no_usage" in stderr


def test_with_no_session_named_every_entry_is_listed(tmp_path: Path) -> None:
    found, stderr = tally(tmp_path, [entry(1, "CODE_REVIEW")])
    assert found["session"] is None and found["no_usage"] == [1]
    assert "no_usage" in stderr
