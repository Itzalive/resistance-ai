"""pr-gate-check.py reads the log folder (#82 rule 6, plan 2 Task 1)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_hook_reads_the_main_checkout_log(repo: Path, worktree: Path) -> None:
    set_mode(worktree, "main-checkout")
    (repo / ".review_log.jsonl").write_text(code_review(), encoding="utf-8")
    (worktree / ".review_log.jsonl").write_text("", encoding="utf-8")  # the worktree's own log is not read
    result = hook(worktree)
    assert result.returncode == 0
    assert result.stdout == ""


def test_stop_reads_the_main_checkout_log(repo: Path, worktree: Path) -> None:
    set_mode(worktree, "main-checkout")
    (repo / ".review_log.jsonl").write_text(code_review("medium"), encoding="utf-8")
    result = hook(worktree, hook_event_name="Stop", session_id="s", stop_hook_active=False,
                  transcript_path=str(worktree / "none.jsonl"), last_assistant_message="")
    assert result.returncode == 0
    assert json.loads(result.stdout)["decision"] == "block"


def test_a_gitattributes_commit_does_not_stale_the_review(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The review sits strictly between the code commit and the .gitattributes commit, a second apart at least.
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, "2026-01-01T00:00:00Z")
    repo = init(tmp_path / "repo")
    monkeypatch.delenv("GIT_AUTHOR_DATE")
    monkeypatch.delenv("GIT_COMMITTER_DATE")
    review = json.dumps({"ts": "2026-01-01T00:00:01Z", "item_id": "82-x", "skill": "reviewing-code",
                         "phase": "CODE_REVIEW", "verdict": "APPROVED", "risk_class": "low"})
    (repo / ".review_log.jsonl").write_text(review + "\n", encoding="utf-8")
    assert cli(repo, "commit").returncode == 0
    assert ".gitattributes" in changed_in(repo)
    result = hook(repo)
    assert result.returncode == 0
    assert result.stdout == ""


def test_hook_imports_log_paths_when_loaded_by_importlib(repo: Path, tmp_path: Path,
                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    module = load(HOOK, "pr_gate_check_82")
    assert isinstance(module.warnings(str(repo)), list)


def test_hook_without_log_paths_fails_open(repo: Path, tmp_path: Path) -> None:
    alone = tmp_path / "alone"
    alone.mkdir()
    script = alone / "pr-gate-check.py"
    script.write_text(HOOK.read_text(encoding="utf-8"), encoding="utf-8")
    (repo / ".review_log.jsonl").write_text("", encoding="utf-8")  # today this warns; without log_paths it can't
    result = hook(repo, script=script)
    assert result.returncode == 0
    assert result.stdout == ""


def test_hook_ignores_an_unknown_run_logs(repo: Path) -> None:
    set_mode(repo, "elsewhere")
    (repo / ".review_log.jsonl").write_text(code_review(), encoding="utf-8")
    result = hook(repo)
    assert result.returncode == 0
    assert result.stdout == ""


def test_main_checkout_git_calls_keep_the_hook_timeouts(repo: Path, worktree: Path,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    set_mode(worktree, "main-checkout")
    (repo / ".review_log.jsonl").write_text(code_review("medium"), encoding="utf-8")
    module, timeouts, real = load(HOOK, "pr_gate_check_82_timeouts"), [], subprocess.run
    def spy(*args, **kwargs):
        timeouts.append(kwargs.get("timeout"))
        return real(*args, **kwargs)
    monkeypatch.setattr(module.subprocess, "run", spy)
    assert module.stop_reason({"cwd": str(worktree), "transcript_path": ""}) is not None
    assert len(timeouts) > 2 and set(timeouts) == {5}  # the log folder's own git calls are bounded too
    timeouts.clear()
    assert module.warnings(str(worktree)) != []
    assert len(timeouts) > 2 and set(timeouts) == {10}
