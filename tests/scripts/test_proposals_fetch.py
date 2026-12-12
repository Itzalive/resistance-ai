"""#132 proposals.py fetch: recognise, create and merge the proposals branch (K4, K5, D9, D28)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin


@pytest.fixture
def pair(tmp_path: Path) -> tuple[Path, Path, Path]:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    b = clone(origin, tmp_path / "b")
    return origin, a, b


def test_no_branch_on_origin_creates_one_orphan_root_with_the_marker(pair) -> None:
    origin, a, _ = pair
    out = proposals(a, "fetch").stdout
    assert "created" in out
    assert git(a, "rev-list", "--count", BRANCH) == "1"
    assert git(a, "rev-list", "--max-parents=0", BRANCH) == git(a, "rev-parse", BRANCH)
    assert set(branch_files(a)) == {".retrospective-proposals", "INDEX.md"}
    assert git(a, "merge-base", "main", BRANCH, check=False) == ""


def test_the_root_is_created_only_when_absent(pair) -> None:
    _, a, _ = pair
    proposals(a, "fetch")
    before = git(a, "rev-parse", BRANCH)
    proposals(a, "fetch")
    assert git(a, "rev-parse", BRANCH) == before


def test_a_failed_ls_remote_stops_and_creates_nothing(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    broken = tmp_path / "broken-ssh.sh"
    broken.write_text("#!/bin/sh\necho 'connection refused' >&2\nexit 255\n")
    broken.chmod(0o755)
    git(a, "config", "core.sshCommand", str(broken))
    result = proposals(a, "fetch", rc=1)
    assert "fetch failed" in result.stderr
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


def test_fetch_prints_the_target_and_refuses_another_push_repository(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    out = proposals(a, "fetch").stdout
    assert "target o/n" in out and "://" not in out and "@" not in out
    git(a, "remote", "set-url", "--push", "origin", "ssh://git@github.com/o/other.git")
    result = proposals(a, "fetch", rc=2)
    assert "o/other" in result.stderr and "://" not in result.stderr


def test_a_branch_without_the_marker_is_refused(pair) -> None:
    _, a, _ = pair
    git(a, "checkout", "-q", "--orphan", BRANCH)
    git(a, "rm", "-rq", "--cached", ".")
    (a / "other.txt").write_text("not ours")
    git(a, "add", "other.txt")
    git(a, "commit", "-qm", "someone else's branch")
    git(a, "push", "-q", "origin", BRANCH)
    git(a, "checkout", "-q", "-f", "main")
    result = proposals(a, "fetch", rc=2)
    assert "marker" in result.stderr


def test_fetch_keeps_an_unpushed_move(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    local = commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    commit_files(a, {"runs/x.md": "---\n{}\n---\n"}, "a moves on")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    assert git(b, "merge-base", "--is-ancestor", local, BRANCH) == ""
    files = branch_files(b)
    assert '"state": "deferred"' in files["proposals/20261212-abcdef.md"] and "runs/x.md" in files


def test_two_moves_of_one_proposal_conflict_and_nothing_is_resolved(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta(state="rejected"))}, "reject")
    git(a, "push", "-q", "origin", BRANCH)
    before = git(b, "rev-parse", BRANCH)
    commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    after_local = git(b, "rev-parse", BRANCH)
    result = proposals(b, "fetch", rc=1)
    assert "conflict" in result.stderr and "20261212-abcdef" in result.stderr
    assert git(b, "rev-parse", BRANCH) == after_local != before
    assert git(b, "worktree", "list").count("\n") == 0


def test_a_label_conflict_keeps_origins_label(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"groups/g-00000001/label": "origin label", "groups/g-00000001/0123456789ab-1": ""}, "a")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {"groups/g-00000001/label": "local label", "groups/g-00000001/0123456789ab-2": ""}, "b")
    proposals(b, "fetch")
    files = branch_files(b)
    assert files["groups/g-00000001/label"] == "origin label"
    assert {"groups/g-00000001/0123456789ab-1", "groups/g-00000001/0123456789ab-2"} <= set(files)


def test_an_index_conflict_is_regenerated(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa")), "INDEX.md": "a\n"}, "a")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb")), "INDEX.md": "b\n"}, "b")
    proposals(b, "fetch")
    index = branch_files(b)["INDEX.md"]
    assert "20261212-aaaaaa" in index and "20261212-bbbbbb" in index


def test_a_leftover_worktree_is_removed_at_start(pair) -> None:
    _, a, _ = pair
    proposals(a, "fetch")
    common = Path(git(a, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    left = common / "retro-proposals-wt-deadbeef"
    git(a, "worktree", "add", "-q", "--detach", str(left), BRANCH)
    proposals(a, "fetch")
    assert not left.exists()
    assert "retro-proposals-wt-" not in git(a, "worktree", "list")


def test_with_no_origin_the_branch_is_local_and_the_run_says_so(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "solo")
    out = proposals(a, "fetch").stdout
    assert "no origin" in out and git(a, "rev-parse", "--verify", BRANCH)


def test_fetch_never_touches_the_checkout(pair) -> None:
    _, a, _ = pair
    (a / "app.py").write_text("x = 2\n")
    git(a, "add", "app.py")
    (a / "app.py").write_text("x = 3\n")
    head, status = git(a, "rev-parse", "HEAD"), git(a, "status", "--porcelain")
    proposals(a, "fetch")
    assert git(a, "rev-parse", "HEAD") == head and git(a, "status", "--porcelain") == status
    assert git(a, "symbolic-ref", "HEAD") == "refs/heads/main"


# --- checkpoint C2: tests that kill the mutants the plan's tests let through ---------------------------------

def _foreign_branch(repo: Path) -> None:
    """A `retrospective-proposals` branch someone else made: no marker."""
    git(repo, "checkout", "-q", "--orphan", BRANCH)
    git(repo, "rm", "-rq", "--cached", ".")
    (repo / "other.txt").write_text("not ours")
    git(repo, "add", "other.txt")
    git(repo, "commit", "-qm", "someone else's branch")
    git(repo, "checkout", "-q", "-f", "main")


def test_create_root_never_overwrites_an_existing_branch(pair) -> None:
    import branchops
    _, a, _ = pair
    proposals(a, "fetch")
    tip = git(a, "rev-parse", BRANCH)
    with pytest.raises(branchops.BranchError):
        branchops.create_root(a)
    assert git(a, "rev-parse", BRANCH) == tip


def test_origins_branch_without_the_marker_is_refused_with_no_local_branch(pair) -> None:
    _, a, b = pair
    _foreign_branch(a)
    git(a, "push", "-q", "origin", BRANCH)
    result = proposals(b, "fetch", rc=2)
    assert "marker" in result.stderr
    assert git(b, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


def test_a_local_branch_without_the_marker_is_refused_against_origins(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    _foreign_branch(b)
    tip = git(b, "rev-parse", BRANCH)
    result = proposals(b, "fetch", rc=2)
    assert "marker" in result.stderr and git(b, "rev-parse", BRANCH) == tip


def test_a_local_branch_without_the_marker_is_refused_with_no_origin(tmp_path: Path) -> None:
    solo = init_repo(tmp_path / "solo")
    _foreign_branch(solo)
    assert "marker" in proposals(solo, "fetch", rc=2).stderr


def test_a_label_origin_deleted_stays_deleted(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    commit_files(a, {"groups/g-00000001/label": "label"}, "a")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"groups/g-00000001/label": None}, "origin drops it")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {"groups/g-00000001/label": "local label"}, "b")
    proposals(b, "fetch")
    assert "groups/g-00000001/label" not in branch_files(b)


def test_a_conflict_outside_proposals_labels_and_index_stops_too(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"runs/x.md": "origin's\n"}, "a")
    git(a, "push", "-q", "origin", BRANCH)
    local = commit_files(b, {"runs/x.md": "local\n"}, "b")
    result = proposals(b, "fetch", rc=1)
    assert "conflict in runs/x.md" in result.stderr and git(b, "rev-parse", BRANCH) == local


def test_a_planted_symlink_never_removes_a_real_worktree(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    proposals(a, "fetch")
    mine = tmp_path / "my-work"
    git(a, "worktree", "add", "-q", "--detach", str(mine), "main")
    (mine / "unsaved.txt").write_text("work in progress")
    common = Path(git(a, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    planted = common / "retro-proposals-wt-0000000000000000"
    planted.symlink_to(mine)
    proposals(a, "fetch")
    assert (mine / "unsaved.txt").read_text() == "work in progress"
    assert str(mine) in git(a, "worktree", "list")
    assert not planted.is_symlink()
