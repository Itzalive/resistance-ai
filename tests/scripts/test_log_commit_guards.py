"""When `review-log.py commit` makes no commit (#82 rule 3, D8, Task 4)."""
from __future__ import annotations

import json
import os
import shutil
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


@pytest.mark.parametrize("branches", [("master",), ("main", "master")], ids=["master", "main-before-master"])
def test_commit_skips_the_fallback_default_branch(tmp_path: Path, branches: tuple[str, ...]) -> None:
    repo = init(tmp_path / "repo", branch=branches[0])
    for name in branches[1:]:
        git(repo, "branch", name)
    append(repo)
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert "default branch" in result.stdout
    assert head(repo) == before


def test_the_default_branch_check_comes_before_the_ignored_log_refusal(tmp_path: Path) -> None:
    repo = init(tmp_path / "repo", branch="main")
    (repo / ".gitignore").write_text(".run_records.jsonl\n", encoding="utf-8")
    run_record(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert "default branch" in result.stdout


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


def test_an_ignored_log_not_yet_written_is_not_refused(repo: Path) -> None:
    (repo / ".gitignore").write_text(".run_records.jsonl\n", encoding="utf-8")
    git(repo, "add", ".gitignore")
    git(repo, "commit", "-qm", "ignore")
    append(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0, result.stderr
    assert ".review_log.jsonl" in changed_in(repo)


def test_a_failed_ls_files_counts_as_untracked(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (repo / ".gitignore").write_text(".run_records.jsonl\n", encoding="utf-8")
    git(repo, "add", ".gitignore")
    git(repo, "commit", "-qm", "ignore")
    run_record(repo)
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "git").write_text(f'#!/bin/sh\nfor a in "$@"; do [ "$a" = ls-files ] && exit 128; done\n'
                              f'exec {shutil.which("git")} "$@"\n', encoding="utf-8")
    (shim / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim}{os.pathsep}{os.environ['PATH']}")
    before = head(repo)
    result = cli(repo, "commit")
    assert result.returncode == 1
    assert ".gitignore" in result.stderr and "main-checkout" in result.stderr
    assert head(repo) == before
