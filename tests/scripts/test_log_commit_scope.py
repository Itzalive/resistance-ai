"""What `review-log.py commit` commits (#82 rule 3, Task 5)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_commit_then_remove_worktree_keeps_the_records(repo: Path, worktree: Path) -> None:
    assert append(worktree).returncode == 0
    assert run_record(worktree).returncode == 0
    result = cli(worktree, "commit", "--message", "chore(log): x run logs")
    assert result.returncode == 0, result.stderr
    git(repo, "worktree", "remove", str(worktree))
    assert "82-x" in git(repo, "show", "feat2:.run_records.jsonl")
    assert "82-x" in git(repo, "show", "feat2:.review_log.jsonl")
    assert git(repo, "log", "-1", "--format=%s", "feat2") == "chore(log): x run logs"


def test_commit_leaves_other_staged_files_out(repo: Path) -> None:
    (repo / "app.py").write_text("x = 2\n", encoding="utf-8")
    git(repo, "add", "app.py")
    append(repo)
    assert cli(repo, "commit").returncode == 0
    assert changed_in(repo) == {".review_log.jsonl", ".gitattributes"}
    assert git(repo, "diff", "--cached", "--name-only") == "app.py"


def test_commit_with_nothing_changed_makes_no_commit(repo: Path) -> None:
    append(repo)
    assert cli(repo, "commit").returncode == 0
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert "nothing to commit" in result.stdout
    assert head(repo) == before


def test_commit_adds_untracked_logs(repo: Path) -> None:
    append(repo)
    run_record(repo)
    assert cli(repo, "commit").returncode == 0
    assert {".review_log.jsonl", ".run_records.jsonl"} <= set(git(repo, "ls-files").split())


def test_commit_on_an_unborn_head(tmp_path: Path) -> None:
    repo = tmp_path / "fresh"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "feat")
    (repo / "other.py").write_text("y = 1\n", encoding="utf-8")
    git(repo, "add", "other.py")
    append(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0, result.stderr
    assert changed_in(repo) == {".review_log.jsonl", ".gitattributes"}
    assert git(repo, "diff", "--cached", "--name-only") == "other.py"


def test_a_failed_commit_exits_1_with_gits_message(repo: Path) -> None:
    refuse_commits(repo)
    append(repo)
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 1
    assert result.stderr.strip()  # git's message, passed through for the agent (D12)
    assert head(repo) == before
    assert items(repo / ".review_log.jsonl") == ["82-x"]


def test_a_failed_add_exits_1_with_gits_message(repo: Path) -> None:
    append(repo)
    (repo / ".git" / "index.lock").write_text("", encoding="utf-8")
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 1
    assert "git add" in result.stderr and "index.lock" in result.stderr
    assert head(repo) == before


def test_a_failed_status_exits_1_rather_than_nothing_to_commit(repo: Path) -> None:
    append(repo)
    (repo / ".git" / "index").write_bytes(b"not an index")
    result = cli(repo, "commit")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "nothing to commit" not in result.stdout
    assert "git status" in result.stderr
    assert not (repo / ".gitattributes").exists(), "a failed status is not a clean .gitattributes"
