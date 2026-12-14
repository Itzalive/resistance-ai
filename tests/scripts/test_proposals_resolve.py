"""#132 resolve <id> --take local|origin (AC44, AC49, D24)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import BRANCH, branch_files, clone, commit_files, front, git, init_repo, meta, proposal_text, proposals, with_origin

A, B = "20261212-aaaaaa", "20261212-bbbbbb"


@pytest.fixture
def conflict(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A)), f"proposals/{B}.md": proposal_text(meta(id=B))}, "two")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    for pid in (A, B):
        m = meta(id=pid, state="rejected")
        m["history"].append({"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "o", "items_at": 2})
        commit_files(a, {f"proposals/{pid}.md": proposal_text(m)}, "origin rejects")
    git(a, "push", "-q", "origin", BRANCH)
    for pid in (A, B):
        m = meta(id=pid, state="deferred")
        m["history"].append({"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "l", "items_at": 2})
        commit_files(b, {f"proposals/{pid}.md": proposal_text(m)}, "local defers")
    proposals(b, "push", rc=1)
    return origin, b


def test_resolve_needs_a_choice_for_every_conflict(conflict) -> None:
    origin, b = conflict
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "resolve", A, "--take", "origin", rc=1)
    assert B in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def test_take_origin_keeps_the_local_move_as_superseded(conflict) -> None:
    origin, b = conflict
    proposals(b, "resolve", A, "--take", "origin", B, "--take", "local")
    files = branch_files(origin)
    a_meta, b_meta = front(files[f"proposals/{A}.md"]), front(files[f"proposals/{B}.md"])
    assert a_meta["state"] == "rejected" and b_meta["state"] == "deferred"
    assert a_meta["history"][-1]["to"] == "deferred" and a_meta["history"][-1]["superseded"] is True
    assert b_meta["history"][-1]["to"] == "rejected" and b_meta["history"][-1]["superseded"] is True
    assert git(b, "rev-parse", BRANCH) == git(origin, "rev-parse", BRANCH)
    assert "history" not in proposals(b, "list").stderr      # a resolve is not reported as a rewrite (plan 2 task 9)


def test_a_skipped_file_from_origin_does_not_block_resolve(tmp_path: Path) -> None:
    # P3-A6: commit_checked reads only what the merge changes against both parents, so a malformed file that
    # someone else pushed is skipped and reported by reads, never a reason the resolve can't finish.
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A))}, "one")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    m = meta(id=A, state="rejected")
    m["history"].append({"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "o", "items_at": 2})
    commit_files(a, {f"proposals/{A}.md": proposal_text(m), "proposals/20261212-bad000.md": "not a proposal"}, "origin")
    git(a, "push", "-q", "origin", BRANCH)
    m = meta(id=A, state="deferred")
    m["history"].append({"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "l", "items_at": 2})
    commit_files(b, {f"proposals/{A}.md": proposal_text(m)}, "local")
    proposals(b, "push", rc=1)
    proposals(b, "resolve", A, "--take", "origin")
    assert git(b, "rev-parse", BRANCH) == git(origin, "rev-parse", BRANCH)
    assert "20261212-bad000" in proposals(b, "list").stderr


def test_the_next_push_succeeds(conflict) -> None:
    origin, b = conflict
    proposals(b, "resolve", A, "--take", "local", B, "--take", "local")
    assert proposals(b, "push").returncode == 0


def test_resolve_with_no_conflict_says_so(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "solo")
    proposals(a, "fetch")
    result = proposals(a, "resolve", A, "--take", "local", rc=2)
    assert "no conflict" in result.stderr
