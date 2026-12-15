"""#132 resolve <id> --take local|origin (AC44, AC49, D24)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, NOW, branch_files, clone, commit_files, front, git, init_repo, meta, proposal_text, proposals, with_origin

import branchops  # noqa: E402
import importlib  # noqa: E402
import store  # noqa: E402

cli = importlib.import_module("proposals")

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


def _move(pid: str, to: str, when: str, why: str, start: str = "proposed") -> dict:
    return {"date": when, "from": start, "to": to, "by": "person", "reason": why, "items_at": 2}


def test_every_losing_move_after_the_shared_history_is_kept(tmp_path: Path) -> None:
    # D24, K13: the losing side made two moves; both stay in history as superseded, in order, and nothing shared
    # with the chosen side is repeated.
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A))}, "one")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    m = meta(id=A, state="rejected")
    m["history"].append(_move(A, "rejected", "2026-12-12T11:00:00Z", "o"))
    commit_files(a, {f"proposals/{A}.md": proposal_text(m)}, "origin rejects")
    git(a, "push", "-q", "origin", BRANCH)
    m = meta(id=A, state="deferred")
    m["history"].append(_move(A, "deferred", "2026-12-12T11:30:00Z", "l1"))
    commit_files(b, {f"proposals/{A}.md": proposal_text(m)}, "local defers")
    m = meta(id=A, state="archived", history=[*m["history"], _move(A, "archived", "2026-12-12T11:40:00Z", "l2", "deferred")])
    commit_files(b, {f"proposals/{A}.md": proposal_text(m)}, "local archives")
    proposals(b, "push", rc=1)
    proposals(b, "resolve", A, "--take", "origin")
    history = front(branch_files(origin)[f"proposals/{A}.md"])["history"]
    assert [(h["to"], h.get("superseded")) for h in history] == [
        ("proposed", None), ("rejected", None), ("deferred", True), ("archived", True)]


def test_a_choice_for_a_proposal_that_does_not_conflict_is_refused(conflict) -> None:
    origin, b = conflict
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    other = "20261212-cccccc"
    result = proposals(b, "resolve", A, "--take", "origin", B, "--take", "local", other, "--take", "local", rc=2)
    assert f"no conflict in proposal {other}" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def test_take_local_keeps_the_file_and_reports_origins_deletion(tmp_path: Path) -> None:
    # D31 (a): the local file is kept byte for byte, and origin's deletion is reported as not kept.
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A))}, "one")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    commit_files(a, {f"proposals/{A}.md": None}, "origin purges")
    git(a, "push", "-q", "origin", BRANCH)
    m = meta(id=A, state="deferred")
    m["history"].append(_move(A, "deferred", "2026-12-12T11:30:00Z", "l"))
    local_text = proposal_text(m)
    commit_files(b, {f"proposals/{A}.md": local_text}, "local defers")
    proposals(b, "push", rc=1)
    out = proposals(b, "resolve", A, "--take", "local").stdout
    assert f"not kept: {A} deleted on origin" in out
    assert branch_files(origin)[f"proposals/{A}.md"] == local_text.strip()
    assert git(b, "rev-parse", BRANCH) == git(origin, "rev-parse", BRANCH)


def test_resolve_checks_the_push_target_before_it_writes(conflict) -> None:
    # K8: a push URL naming another repository stops resolve before the fetch, so no merge is committed locally.
    origin, b = conflict
    git(b, "config", "--add", "remote.origin.pushurl", "ssh://git@github.com/o/other.git")
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "resolve", A, "--take", "origin", B, "--take", "local", rc=2)
    assert "o/other" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def test_a_bad_or_repeated_id_is_refused_before_the_checkout_is_found(tmp_path: Path) -> None:
    outside = tmp_path / "not-a-checkout"
    outside.mkdir()
    result = proposals(outside, "resolve", "../x", "--take", "local", rc=2)
    assert "not a proposal id" in result.stderr and "../x" not in result.stderr
    result = proposals(outside, "resolve", A, "--take", "origin", A, "--take", "local", rc=2)
    assert "named twice" in result.stderr


def test_resolve_regenerates_the_index(conflict) -> None:
    origin, b = conflict
    proposals(b, "resolve", A, "--take", "origin", B, "--take", "local")
    merged = store.read_branch(origin, BRANCH)
    assert branch_files(origin)["INDEX.md"] == store.render_index(list(merged.proposals.values())).strip()


def test_origins_branch_without_the_marker_stops_resolve(conflict) -> None:
    origin, b = conflict
    a = clone(origin, origin.parent / "c")
    proposals(a, "fetch")
    commit_files(a, {store.MARKER: None}, "no marker")
    git(a, "push", "-q", "origin", BRANCH)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "resolve", A, "--take", "origin", B, "--take", "local", rc=2)
    assert "marker" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def _spy_git(monkeypatch, on_update_ref=None) -> list[list[str]]:
    seen: list[list[str]] = []
    real = branchops.git_argv

    def spy(root, *args, **kw):
        seen.append(list(args))
        if on_update_ref is not None and args[:1] == ("update-ref",) and branchops.REF in args:
            on_update_ref()
        return real(root, *args, **kw)
    monkeypatch.setattr(branchops, "git_argv", spy)
    return seen


def test_resolve_pushes_only_after_it_commits_and_never_forces(conflict, monkeypatch) -> None:
    origin, b = conflict
    monkeypatch.chdir(b)
    seen = _spy_git(monkeypatch)
    assert cli.main(["resolve", A, "--take", "origin"]) == 1
    assert not [args for args in seen if args[:1] == ["push"]], "an aborted resolve pushed"
    assert cli.main(["resolve", A, "--take", "origin", B, "--take", "local"]) == 0
    assert [args for args in seen if args[:1] == ["push"]], "the resolve did not push"
    for args in seen:
        assert "reset" not in args, args
        if "--force" in args or "-f" in args:
            assert args[:2] == ["worktree", "remove"], args
        if args[:1] == ["push"]:
            assert not any(arg.startswith(("+", "--force")) for arg in args), args


def test_resolve_never_overwrites_a_concurrent_write(conflict, monkeypatch) -> None:
    origin, b = conflict
    monkeypatch.chdir(b)
    moved: dict[str, str] = {}

    def race() -> None:
        if not moved:
            cur = git(b, "rev-parse", BRANCH)
            new = git(b, "commit-tree", git(b, "rev-parse", f"{cur}^{{tree}}"), "-p", cur, "-m", "decide")
            git(b, "update-ref", branchops.REF, new)
            moved["to"] = new
    _spy_git(monkeypatch, race)
    assert cli.main(["resolve", A, "--take", "origin", B, "--take", "local"]) == 1
    assert git(b, "rev-parse", BRANCH) == moved["to"]


def test_a_resolved_file_a_read_would_skip_is_never_committed(tmp_path: Path) -> None:
    # P3-A6: the merge goes through commit_checked. Here the kept loser's move pushes the file over 20 KB.
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    local = meta(id=A, state="deferred")
    local["history"].append(_move(A, "deferred", "2026-12-12T11:30:00Z", "l" * 2000))
    size = len(proposal_text(local, ""))
    body = "x" * (store.MAX_BYTES - size - 50) + "\n"
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A), body)}, "one")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    m = meta(id=A, state="rejected")
    m["history"].append(_move(A, "rejected", "2026-12-12T11:00:00Z", "o"))
    commit_files(a, {f"proposals/{A}.md": proposal_text(m, body)}, "origin rejects")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {f"proposals/{A}.md": proposal_text(local, body)}, "local defers")
    proposals(b, "push", rc=1)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "resolve", A, "--take", "origin", rc=1)
    assert "over 20 KB" in result.stderr and "nothing was committed" in result.stderr
    assert A in result.stderr                       # AC60: the refusal names the proposal
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def test_a_conflict_outside_the_proposals_stops_resolve(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    name = store.run_file_name(NOW, "aaaaaaaaaaaaaaaa")
    for repo, change in ((a, "d"), (b, "e")):
        run = {"version": 1, "nonce": "aaaaaaaaaaaaaaaa", "date": NOW,
               "covered": [{"change": change * 40, "target": change * 40, "blob": "c" * 40}]}
        commit_files(repo, {name: store.render_run(run)}, "run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push", rc=1)
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "resolve", A, "--take", "local", rc=1)
    assert f"conflict in {name}" in result.stderr and "only proposal files" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before
