"""When `review-log.py commit` makes no commit (#82 rule 3, D8, D11, Task 4)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_commit_under_main_checkout_does_nothing(repo: Path, worktree: Path) -> None:
    set_mode(worktree, "main-checkout")
    append(worktree)
    before = head(worktree)
    result = cli(worktree, "commit")
    assert result.returncode == 0
    assert "main-checkout" in result.stdout
    assert head(worktree) == before
    assert git(worktree, "diff", "--cached", "--name-only") == ""


def test_commit_outside_git_does_nothing(tmp_path: Path) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    result = cli(plain, "commit")
    assert result.returncode == 0
    assert "not a git repository" in result.stdout


@pytest.mark.parametrize("setup", ["main", "origin-trunk"])
def test_commit_skips_the_default_branch(tmp_path: Path, setup: str) -> None:
    if setup == "main":
        repo = init(tmp_path / "repo", branch="main")
    else:
        origin = init(tmp_path / "origin", branch="trunk")
        repo = tmp_path / "repo"
        git(tmp_path, "clone", "-q", str(origin), str(repo))
        git(repo, "config", "user.name", "t")
        git(repo, "config", "user.email", "t@example.com")
    append(repo)
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert "default branch" in result.stdout
    assert head(repo) == before
    assert (repo / ".review_log.jsonl").exists()


def test_the_default_branch_check_comes_before_the_ignored_log_refusal(tmp_path: Path) -> None:
    repo = init(tmp_path / "repo", branch="main")
    (repo / ".gitignore").write_text(".run_records.jsonl\n", encoding="utf-8")
    run_record(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert "default branch" in result.stdout


def test_commit_makes_no_commit_on_a_detached_head(repo: Path) -> None:
    git(repo, "checkout", "-q", "--detach")
    append(repo)
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert "HEAD is detached" in result.stdout
    assert head(repo) == before
    assert items(repo / ".review_log.jsonl") == ["82-x"]


@pytest.mark.parametrize(("operation", "args"), [("merge", ("merge", "side")),
                                                 ("cherry-pick", ("cherry-pick", "side")),
                                                 ("revert", ("revert", "--no-edit", "side")),
                                                 ("rebase", ("rebase", "side")),
                                                 ("rebase", ("rebase", "--apply", "side")),
                                                 ("bisect", ("bisect", "start"))])
def test_commit_makes_no_commit_while_an_operation_is_in_progress(repo: Path, operation: str,
                                                                  args: tuple[str, ...]) -> None:
    conflict(repo)
    git(repo, *args, check=False)
    append(repo)
    before = git(repo, "rev-parse", "HEAD")
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert f"a {operation} is in progress" in result.stdout
    assert git(repo, "rev-parse", "HEAD") == before
    assert items(repo / ".review_log.jsonl") == ["82-x"]


def test_commit_refuses_an_untracked_ignored_log(repo: Path) -> None:
    (repo / ".gitignore").write_text(".run_records.jsonl\n", encoding="utf-8")
    git(repo, "add", ".gitignore")
    git(repo, "commit", "-qm", "ignore")
    run_record(repo)
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 1
    assert ".gitignore" in result.stderr and "main-checkout" in result.stderr
    assert head(repo) == before
