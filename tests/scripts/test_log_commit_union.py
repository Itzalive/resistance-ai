"""The union lines `review-log.py commit` adds (#82 rule 3, D3, D12, Task 5)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_commit_creates_gitattributes_once(repo: Path) -> None:
    append(repo)
    run_record(repo)
    assert cli(repo, "commit").returncode == 0
    text = (repo / ".gitattributes").read_text(encoding="utf-8")
    assert text == ".review_log.jsonl merge=union\n.run_records.jsonl merge=union\n"
    append(repo)
    assert cli(repo, "commit").returncode == 0
    assert (repo / ".gitattributes").read_text(encoding="utf-8") == text
    assert ".gitattributes" not in changed_in(repo)


def test_commit_respects_a_glob_union_line(repo: Path) -> None:
    (repo / ".gitattributes").write_text("*.jsonl merge=union\n", encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    append(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert result.stderr == ""
    assert (repo / ".gitattributes").read_text(encoding="utf-8") == "*.jsonl merge=union\n"


@pytest.mark.parametrize("value", ["-merge", "merge=binary"])
def test_commit_warns_on_another_merge_value(repo: Path, value: str) -> None:
    (repo / ".gitattributes").write_text(f".review_log.jsonl {value}\n", encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    append(repo)
    run_record(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert ".review_log.jsonl" in result.stderr and "merge" in result.stderr
    assert (repo / ".gitattributes").read_text(encoding="utf-8") == (
        f".review_log.jsonl {value}\n.run_records.jsonl merge=union\n")


@pytest.mark.parametrize("staged", [False, True], ids=["unstaged", "staged"])
def test_commit_never_commits_someone_elses_gitattributes_edit(repo: Path, staged: bool) -> None:
    (repo / ".gitattributes").write_text("*.png binary\n", encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    (repo / ".gitattributes").write_text("*.png binary\n*.jpg binary\n", encoding="utf-8")
    if staged:
        git(repo, "add", ".gitattributes")
    append(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert ".gitattributes" in result.stderr
    assert changed_in(repo) == {".review_log.jsonl"}
    assert (repo / ".gitattributes").read_text(encoding="utf-8") == "*.png binary\n*.jpg binary\n"
    assert git(repo, "status", "--porcelain", "--", ".gitattributes").strip()


def test_an_untracked_gitattributes_is_someone_elses(repo: Path) -> None:
    (repo / ".gitattributes").write_text("*.png binary\n", encoding="utf-8")
    git(repo, "rm", "-q", "--cached", "--ignore-unmatch", ".gitattributes")
    append(repo)
    result = cli(repo, "commit")
    assert result.returncode == 0
    assert ".gitattributes" in result.stderr
    assert changed_in(repo) == {".review_log.jsonl"}
    assert "??" in git(repo, "status", "--porcelain", "--", ".gitattributes")


def test_a_union_line_goes_on_its_own_line(repo: Path) -> None:
    (repo / ".gitattributes").write_text("*.png binary", encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    append(repo)
    assert cli(repo, "commit").returncode == 0
    assert (repo / ".gitattributes").read_text(encoding="utf-8") == "*.png binary\n.review_log.jsonl merge=union\n"


def test_two_branches_merge_both_lines(repo: Path) -> None:
    append(repo, item="base")
    assert cli(repo, "commit").returncode == 0
    git(repo, "branch", "other")
    append(repo, item="ours")
    assert cli(repo, "commit").returncode == 0
    git(repo, "checkout", "-q", "other")
    append(repo, item="theirs")
    assert cli(repo, "commit").returncode == 0
    git(repo, "checkout", "-q", "feat")
    git(repo, "merge", "-q", "--no-edit", "other")
    assert len(git(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()) == 3  # a real merge, not a fast-forward
    assert git(repo, "status", "--porcelain") == ""
    assert sorted(items(repo / ".review_log.jsonl")) == ["base", "ours", "theirs"]
