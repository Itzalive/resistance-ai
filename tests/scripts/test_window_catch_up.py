"""#132 window.py catch-up: what remains, against retro_catch_up_max (D20, AC5, AC5b, AC6)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import WINDOW, git, init_repo, run_script


def merges(repo: Path, n: int) -> list[str]:
    (repo / ".gitattributes").write_text(".review_log.jsonl merge=union\n.run_records.jsonl merge=union\n")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    revs = []
    for i in range(n):
        git(repo, "checkout", "-q", "-b", f"b{i}")
        (repo / "app.py").write_text(f"x = {i}\n")
        git(repo, "commit", "-qam", f"code {i}")
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "-q", "--no-ff", "--no-edit", f"b{i}")
        revs.append(git(repo, "rev-parse", "HEAD"))
    return revs


def config(repo: Path, **values: object) -> None:
    (repo / ".claude").mkdir(exist_ok=True)
    (repo / ".claude" / "resistance-engine.json").write_text(json.dumps(values))


def test_catch_up_reports_the_cap_and_what_remains(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    revs = merges(repo, 12)
    config(repo, retro_catch_up_max=10)
    out = json.loads(run_script(WINDOW, repo, "catch-up", "--since", revs[0]).stdout)
    assert out == {"cap": 10, "pending": 12, "batch": 5}


def test_a_batch_larger_than_the_cap_exits_2(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    revs = merges(repo, 2)
    config(repo, retro_catch_up_max=3, retro_pending_max=5)
    result = run_script(WINDOW, repo, "catch-up", "--since", revs[0], rc=2)
    assert "retro_pending_max" in result.stderr and "at most 3" in result.stderr


def test_the_cap_defaults_to_25(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    revs = merges(repo, 2)
    assert json.loads(run_script(WINDOW, repo, "catch-up", "--since", revs[0]).stdout)["cap"] == 25


def test_max_catch_up_overrides_the_key(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    revs = merges(repo, 2)
    config(repo, retro_catch_up_max=10, retro_pending_max=3)
    out = json.loads(run_script(WINDOW, repo, "catch-up", "--since", revs[0], "--max-catch-up", "3").stdout)
    assert out == {"cap": 3, "pending": 2, "batch": 3}


def test_a_max_catch_up_below_the_batch_exits_2(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    revs = merges(repo, 2)
    config(repo, retro_catch_up_max=10)
    result = run_script(WINDOW, repo, "catch-up", "--since", revs[0], "--max-catch-up", "3", rc=2)
    assert "retro_pending_max" in result.stderr and "at most 3" in result.stderr


@pytest.mark.parametrize("value", [0, -1, "5", True])
def test_a_bad_key_exits_2(tmp_path: Path, value: object) -> None:
    repo = init_repo(tmp_path / "r")
    merges(repo, 1)
    config(repo, retro_catch_up_max=value)
    result = run_script(WINDOW, repo, "catch-up", rc=2)
    assert "retro_catch_up_max in .claude/resistance-engine.json must be a whole number of at least 1" in result.stderr


def test_a_first_run_without_since_exits_2_with_pendings_message(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    (repo / ".run_records.jsonl").write_text(json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "1", "skill": "build",
        "triage": None, "reviews": {}, "findings": {}, "tokens": {}, "friction": []}) + "\n")
    git(repo, "add", ".run_records.jsonl")
    git(repo, "commit", "-qm", "logs")
    result = run_script(WINDOW, repo, "catch-up", rc=2)
    assert "--since" in result.stderr


def test_nothing_pending_is_zero(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    assert json.loads(run_script(WINDOW, repo, "catch-up").stdout) == {"cap": 25, "pending": 0, "batch": 5}
