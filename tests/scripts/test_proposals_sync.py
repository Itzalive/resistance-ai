"""#132 sync: archive accepted proposals whose issue is closed; only ids are read (AC34, A18)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from retro_support import BRANCH, NOW, branch_files, commit_files, front, git, init_repo, meta, proposal_text, proposals, with_origin


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    (r / ".claude").mkdir()
    (r / ".claude" / "resistance-engine.json").write_text(json.dumps({"issue_tracker": "github", "tracker_comments": True}))
    proposals(r, "fetch")
    commit_files(r, {
        "proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa", state="accepted", issue="7"), "BODY A\n"),
        "proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb", state="accepted"), "BODY B\n"),
        "proposals/20261212-cccccc.md": proposal_text(meta(id="20261212-cccccc", state="proposed", issue="8"), "BODY C\n")}, "three")
    return r


def test_list_prints_proposal_and_issue_ids_only(repo: Path) -> None:
    out = proposals(repo, "sync", "--list").stdout
    assert out.split() == ["20261212-aaaaaa", "7"]


def test_only_listed_accepted_ids_are_archived(repo: Path) -> None:
    result = proposals(repo, "sync", "--closed", "20261212-aaaaaa", "20261212-cccccc", rc=2)
    assert "20261212-cccccc" in result.stderr
    files = branch_files(repo)
    assert front(files["proposals/20261212-aaaaaa.md"])["state"] == "accepted"
    proposals(repo, "sync", "--closed", "20261212-aaaaaa")
    m = front(branch_files(repo)["proposals/20261212-aaaaaa.md"])
    assert m["state"] == "archived" and m["history"][-1] == {
        "date": NOW, "from": "accepted", "to": "archived", "by": "person", "reason": "issue closed", "items_at": 2}


def test_closed_refuses_each_id_without_an_accepted_issue(repo: Path) -> None:
    # bbbbbb is accepted with no issue, cccccc has an issue but is proposed: both are named, nothing moves.
    before = git(repo, "rev-parse", BRANCH)
    result = proposals(repo, "sync", "--closed", "20261212-bbbbbb", "20261212-cccccc", rc=2)
    assert "20261212-bbbbbb" in result.stderr and "20261212-cccccc" in result.stderr
    assert git(repo, "rev-parse", BRANCH) == before


@pytest.mark.parametrize("config", [{}, {"issue_tracker": "none"}])
def test_with_no_tracker_sync_says_to_archive_by_hand(repo: Path, config: dict) -> None:
    (repo / ".claude" / "resistance-engine.json").write_text(json.dumps(config))
    assert "decide" in proposals(repo, "sync", "--list", rc=2).stderr


def test_sync_runs_no_tracker_command(repo: Path, tmp_path: Path) -> None:
    # A18, AC34: the person runs issues.md's state command; sync reads only the ids it is given.
    bin_dir, called = tmp_path / "bin", tmp_path / "called"
    bin_dir.mkdir()
    for tool in ("gh", "glab", "jira", "linear", "bd", "curl"):
        (bin_dir / tool).write_text(f"#!/bin/sh\necho {tool} >> '{called}'\n")
        (bin_dir / tool).chmod(0o755)
    env = {"PATH": f"{bin_dir}:{os.environ['PATH']}"}
    proposals(repo, "sync", "--list", env=env)
    proposals(repo, "sync", "--closed", "20261212-aaaaaa", env=env)
    assert not called.exists()


def test_closed_pushes_the_archive(tmp_path: Path) -> None:
    r = init_repo(tmp_path / "r")
    origin = with_origin(r, tmp_path)
    (r / ".claude").mkdir()
    (r / ".claude" / "resistance-engine.json").write_text(json.dumps({"issue_tracker": "github", "tracker_comments": True}))
    proposals(r, "fetch")
    commit_files(r, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa", state="accepted", issue="7"))}, "one")
    proposals(r, "sync", "--closed", "20261212-aaaaaa")
    assert front(branch_files(origin)["proposals/20261212-aaaaaa.md"])["state"] == "archived"
