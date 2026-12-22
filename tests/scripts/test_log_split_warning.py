"""The split-log warning in a linked worktree (#82 rule 1, AC20, Task 3)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_split_warning_only_for_lines_this_log_lacks(repo: Path, worktree: Path) -> None:
    line = json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "x", "phase": "CODE_REVIEW"})
    (repo / ".review_log.jsonl").write_text(line + "\n", encoding="utf-8")
    result = append(worktree, item="x")
    assert result.returncode == 0
    assert str(repo) in result.stderr and "lines for x " in result.stderr
    assert append(worktree, item="y").stderr == ""
    shared = worktree / ".review_log.jsonl"
    shared.write_text(line + " \r\n" + shared.read_text(encoding="utf-8"), encoding="utf-8")
    assert append(worktree, item="x").stderr == "", "lines compare after rstrip() (spec rule 1)"


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="needs /dev/full")
def test_a_split_warning_that_cannot_be_printed_does_not_make_the_line_look_failed(repo: Path, worktree: Path) -> None:
    line = json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "x", "phase": "CODE_REVIEW"})
    (repo / ".review_log.jsonl").write_text(line + "\n", encoding="utf-8")
    with open("/dev/full", "w") as full:
        result = subprocess.run([sys.executable, str(CLI), "append", "--item-id", "x", "--skill", "reviewing-code",
                                 "--phase", "CODE_SELF_REVIEW", "--round", "1", "--verdict", "APPROVED",
                                 "--orchestrator", "m", "--reviewer-model", "m", "--independence", "self"],
                                cwd=worktree, stdout=subprocess.PIPE, stderr=full, text=True)
    assert (result.returncode, items(worktree / ".review_log.jsonl")) == (0, ["x"])


def test_split_warning_strips_the_other_logs_lines_too(repo: Path, worktree: Path) -> None:
    line = json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "x", "phase": "CODE_REVIEW"})
    (repo / ".review_log.jsonl").write_text(line + " \t\n", encoding="utf-8")
    (worktree / ".review_log.jsonl").write_text(line + "\n", encoding="utf-8")
    assert append(worktree, item="x").stderr == "", "the main log's line also compares after rstrip() (spec rule 1)"


def test_split_warning_after_a_move_to_main_checkout(repo: Path, worktree: Path) -> None:
    # Spec rule 1, the other direction: the worktree's own log holds lines the main checkout's log lacks.
    line = json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "x", "phase": "CODE_REVIEW"})
    (worktree / ".review_log.jsonl").write_text(line + "\n", encoding="utf-8")
    set_mode(worktree, "main-checkout")
    result = append(worktree, item="x")
    assert result.returncode == 0
    assert items(repo / ".review_log.jsonl") == ["x"]
    assert str(worktree / ".review_log.jsonl") in result.stderr and "lines for x " in result.stderr
    assert append(worktree, item="y").stderr == ""


def test_an_explicit_log_skips_the_split_warning(repo: Path, worktree: Path) -> None:
    line = json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "x", "phase": "CODE_REVIEW"})
    (repo / ".review_log.jsonl").write_text(line + "\n", encoding="utf-8")
    result = cli(worktree, "append", "--item-id", "x", "--skill", "reviewing-code", "--phase", "CODE_SELF_REVIEW",
                 "--round", "1", "--verdict", "APPROVED", "--orchestrator", "m", "--reviewer-model", "m",
                 "--independence", "self", "--log", "here.jsonl")
    assert result.returncode == 0 and result.stderr == "", "an explicit --log is used as given (spec rule 1, MNC3)"
    assert items(worktree / "here.jsonl") == ["x"]


def survivability_round_two(cwd: Path, item: str = "x") -> subprocess.CompletedProcess[str]:
    return cli(cwd, "append", "--item-id", item, "--skill", "survivability", "--phase", "SURVIVABILITY",
               "--round", "2", "--verdict", "PASS", "--orchestrator", "m", "--reviewer-model", "m",
               "--independence", "self", "--mutation-lane", "full", "--first-slate", "2/4",
               "--reason", "FAIL -> hardened")


def test_round_order_names_the_other_log_that_holds_round_one(repo: Path, worktree: Path) -> None:
    line = json.dumps({"item_id": "x", "phase": "SURVIVABILITY", "round": 1, "verdict": "FAIL"})
    (repo / ".review_log.jsonl").write_text(line + "\n", encoding="utf-8")

    result = survivability_round_two(worktree)

    assert result.returncode == 2
    assert "review-log: round-order:" in result.stderr
    assert str(repo / ".review_log.jsonl") in result.stderr
    assert "log the first slate as round 1" not in result.stderr
    assert items(worktree / ".review_log.jsonl") == []


def test_round_order_with_no_round_one_anywhere_says_log_it_or_merge(repo: Path, worktree: Path) -> None:
    result = survivability_round_two(worktree)

    assert result.returncode == 2
    assert "log the first slate as round 1" in result.stderr
    assert "merge that branch in" in result.stderr

