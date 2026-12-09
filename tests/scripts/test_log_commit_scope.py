"""What `review-log.py commit` commits, and its undo on failure (#82 rule 3, D11, Task 6)."""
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


def test_a_failed_commit_undoes_its_own_steps(repo: Path) -> None:
    refuse_commits(repo)
    (repo / "app.py").write_text("x = 2\n", encoding="utf-8")
    git(repo, "add", "app.py")
    append(repo)
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 1
    assert head(repo) == before
    assert not (repo / ".gitattributes").exists()
    assert git(repo, "diff", "--cached", "--name-only") == "app.py"
    assert items(repo / ".review_log.jsonl") == ["82-x"]
    assert result.stderr.strip()  # git's message is passed through


def test_a_failed_commit_restores_an_existing_gitattributes(repo: Path) -> None:
    (repo / ".gitattributes").write_text("*.png binary", encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    refuse_commits(repo)
    append(repo)
    assert cli(repo, "commit").returncode == 1
    assert git(repo, "diff", "--cached", "--name-only") == ""
    assert (repo / ".gitattributes").read_text(encoding="utf-8") == "*.png binary"
    assert git(repo, "status", "--porcelain", "--", ".gitattributes") == ""
