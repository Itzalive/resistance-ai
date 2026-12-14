"""#132 sync: archive accepted proposals whose issue is closed; only ids are read (AC34, A18)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import branch_files, commit_files, front, init_repo, meta, proposal_text, proposals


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
    assert m["state"] == "archived" and m["history"][-1]["reason"] == "issue closed"


def test_with_no_tracker_sync_says_to_archive_by_hand(repo: Path) -> None:
    (repo / ".claude" / "resistance-engine.json").write_text("{}")
    assert "decide" in proposals(repo, "sync", "--list", rc=2).stderr
