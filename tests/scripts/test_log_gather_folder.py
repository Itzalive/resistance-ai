"""gather.py's copy of the log-folder rule (#82 rule 2, AC10, plan 2 Task 2)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_gather_finds_the_same_folder(tmp_path: Path) -> None:
    shared = load(REPO / "skills" / "recording-runs" / "scripts" / "log_paths.py", "log_paths_82")
    copy = load(GATHER, "gather_82")
    for name, cwd in folders(tmp_path).items():
        assert copy.log_dir(cwd) == shared.log_dir(cwd), name


def test_gather_reads_the_log_folder_by_default(repo: Path, worktree: Path) -> None:
    set_mode(worktree, "main-checkout")
    assert run_record(worktree).returncode == 0
    result = subprocess.run([sys.executable, str(GATHER), "--item", "82-x"], cwd=worktree / ".claude", capture_output=True,
                            text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    assert [run["item_id"] for run in json.loads(result.stdout)["runs"]] == ["82-x"]


def test_gather_reads_the_review_log_in_the_log_folder_by_default(repo: Path, worktree: Path) -> None:
    set_mode(worktree, "main-checkout")
    assert append(worktree).returncode == 0
    assert not (worktree / ".review_log.jsonl").exists()
    result = subprocess.run([sys.executable, str(GATHER), "--item", "82-x"], cwd=worktree / ".claude", capture_output=True,
                            text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    assert [entry["item_id"] for entry in json.loads(result.stdout)["reviews"]] == ["82-x"]



def test_gather_reads_the_run_records_in_the_log_folder_when_only_log_is_given(repo: Path, worktree: Path,
                                                                                tmp_path: Path) -> None:
    set_mode(worktree, "main-checkout")
    assert run_record(worktree).returncode == 0
    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    result = subprocess.run([sys.executable, str(GATHER), "--item", "82-x", "--log", str(empty)], cwd=worktree,
                            capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    assert [run["item_id"] for run in json.loads(result.stdout)["runs"]] == ["82-x"]
