"""Where the run logs live (#82 rule 1, Task 2)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_append_in_a_worktree_subfolder_writes_to_the_worktree_root(repo: Path, worktree: Path) -> None:
    sub = worktree / "sub"
    sub.mkdir()
    result = append(sub)
    assert result.returncode == 0, result.stderr
    assert items(worktree / ".review_log.jsonl") == ["82-x"]
    assert not (sub / ".review_log.jsonl").exists()
    assert not (repo / ".review_log.jsonl").exists()


def test_main_checkout_writes_to_the_main_root(repo: Path, worktree: Path) -> None:
    set_mode(worktree, "main-checkout")
    assert append(worktree).returncode == 0
    assert run_record(worktree).returncode == 0
    assert items(repo / ".review_log.jsonl") == ["82-x"]
    assert items(repo / ".run_records.jsonl") == ["82-x"]
    assert not (worktree / ".review_log.jsonl").exists()
    assert not (worktree / ".run_records.jsonl").exists()


def test_unknown_mode_warns_and_writes_to_the_checkout_root(repo: Path, worktree: Path) -> None:
    set_mode(worktree, "elsewhere")
    result = append(worktree)
    assert result.returncode == 0
    assert "run_logs" in result.stderr and "elsewhere" in result.stderr
    assert items(worktree / ".review_log.jsonl") == ["82-x"]


def test_bad_config_means_committed(repo: Path, worktree: Path) -> None:
    set_mode(worktree, None, raw="{not json")
    result = append(worktree)
    assert result.returncode == 0
    assert items(worktree / ".review_log.jsonl") == ["82-x"]
    assert not (repo / ".review_log.jsonl").exists()


def test_an_unreadable_config_means_committed(repo: Path, worktree: Path) -> None:
    (worktree / CONFIG).mkdir(parents=True)  # a folder where the file should be: reading it fails
    assert append(worktree).returncode == 0
    assert items(worktree / ".review_log.jsonl") == ["82-x"]
    assert not (repo / ".review_log.jsonl").exists()


def test_outside_git_writes_to_the_cwd(tmp_path: Path) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    assert append(plain).returncode == 0
    assert items(plain / ".review_log.jsonl") == ["82-x"]


def test_explicit_log_path_is_used_as_given(repo: Path) -> None:
    sub = repo / "sub"
    sub.mkdir()
    result = cli(sub, "append", "--item-id", "x", "--skill", "reviewing-code", "--phase", "CODE_SELF_REVIEW",
                 "--round", "1", "--verdict", "APPROVED", "--orchestrator", "m", "--reviewer-model", "m",
                 "--independence", "self", "--log", "here.jsonl")
    assert result.returncode == 0
    assert items(sub / "here.jsonl") == ["x"]
    assert not (repo / ".review_log.jsonl").exists()


def test_main_checkout_in_a_submodule(tmp_path: Path) -> None:
    inner = init(tmp_path / "inner")
    outer = init(tmp_path / "outer", branch="main")
    git(outer, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(inner), "mod")
    git(outer, "commit", "-qm", "add mod")
    mod = outer / "mod"
    set_mode(mod, "main-checkout")
    assert append(mod).returncode == 0
    assert items(mod / ".review_log.jsonl") == ["82-x"]
    wt = tmp_path / "wt-mod"
    git(mod, "worktree", "add", "-q", "-b", "feat2", str(wt))
    set_mode(wt, "main-checkout")
    assert append(wt, item="y").returncode == 0
    assert items(mod / ".review_log.jsonl") == ["82-x", "y"]
    assert not (wt / ".review_log.jsonl").exists()
    assert not list((outer / ".git").rglob(".review_log.jsonl"))


def test_main_checkout_under_a_bare_first_entry_uses_the_checkout_root(tmp_path: Path) -> None:
    init(tmp_path / "src")
    bare = tmp_path / "bare.git"
    git(tmp_path, "clone", "-q", "--bare", str(tmp_path / "src"), str(bare))
    wt = tmp_path / "wt"
    git(bare, "worktree", "add", "-q", "-b", "feat2", str(wt))
    set_mode(wt, "main-checkout")
    assert append(wt).returncode == 0
    assert items(wt / ".review_log.jsonl") == ["82-x"]
