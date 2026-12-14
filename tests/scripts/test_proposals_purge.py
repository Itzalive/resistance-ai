"""#132 D31 (d): after a purge rewrites origin, fetch, resolve and push fail closed (AC60)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin

import branchops  # noqa: E402

P, Q, C = "20261212-aaaaaa", "20261212-bbbbbb", "20261212-cccccc"
STEPS = ("git fetch origin +retrospective-proposals:refs/remotes/origin/retrospective-proposals",
         "git branch -f retrospective-proposals origin/retrospective-proposals")


def force(origin: Path, a: Path, refspec: str) -> None:
    """The person's purge push (D16), the one force-push; the fixture origin refuses it unless allowed."""
    git(origin, "config", "receive.denyNonFastForwards", "false")
    git(a, "push", "-q", "--force", "origin", refspec)
    git(origin, "config", "receive.denyNonFastForwards", "true")


def two_clones(tmp_path: Path) -> tuple[Path, Path, Path, str]:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{P}.md": proposal_text(meta(id=P))}, "P")
    leak = commit_files(a, {f"proposals/{Q}.md": proposal_text(meta(id=Q))}, "Q, which a purge removes")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b, leak


@pytest.fixture
def purged(tmp_path: Path) -> tuple[Path, Path, str]:
    """b fetched P and Q; then a rewrites the branch without Q's commit, adds one, and force-pushes."""
    origin, a, b, leak = two_clones(tmp_path)
    git(a, "update-ref", f"refs/heads/{BRANCH}", git(a, "rev-parse", f"{leak}~1"))
    commit_files(a, {f"proposals/{C}.md": proposal_text(meta(id=C))}, "after the purge")
    force(origin, a, BRANCH)
    return origin, b, leak


@pytest.mark.parametrize("command", [("fetch",), ("push",), ("resolve", P, "--take", "local")],
                         ids=["fetch", "push", "resolve"])
def test_a_purge_fails_closed_in_fetch_resolve_and_push(purged, command: tuple) -> None:
    origin, b, leak = purged
    commit_files(b, {f"proposals/{P}.md": proposal_text(meta(id=P, state="deferred"))}, "an unpushed move")
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, *command, rc=1)
    assert result.stderr.index(STEPS[0]) < result.stderr.index(STEPS[1])
    assert "redo any unpushed decide" in result.stderr and "unpushed run records" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin
    assert git(b, "rev-parse", branchops.ORIGIN_REF) == leak


def test_fetch_keeps_refusing_and_the_old_tip_stays(purged) -> None:
    origin, b, leak = purged
    proposals(b, "fetch", rc=1)
    proposals(b, "fetch", rc=1)
    assert git(b, "rev-parse", branchops.ORIGIN_REF) == leak
    assert git(b, "for-each-ref", "refs/retro-proposals/") == ""        # no temporary ref is left behind


def test_the_purge_steps_work(purged) -> None:
    origin, b, leak = purged
    proposals(b, "fetch", rc=1)
    git(b, "fetch", "-q", "origin", f"+{BRANCH}:refs/remotes/origin/{BRANCH}")
    git(b, "branch", "-f", BRANCH, f"origin/{BRANCH}")
    proposals(b, "fetch")
    assert not branchops._ancestor(b, leak, branchops.REF)
    files = branch_files(b)
    assert f"proposals/{Q}.md" not in files and f"proposals/{C}.md" in files


def test_with_no_earlier_fetch_the_check_does_not_apply(purged) -> None:
    origin, b, leak = purged
    git(b, "update-ref", "-d", branchops.ORIGIN_REF)
    git(b, "update-ref", "-d", f"refs/heads/{BRANCH}")
    out = proposals(b, "fetch").stdout
    assert "fetched origin's proposals branch" in out and f"proposals/{Q}.md" not in branch_files(b)


def test_a_purge_that_rewinds_origin_is_refused_before_the_push(tmp_path: Path) -> None:
    # The purge only drops Q's commit, so origin's new tip is an ancestor of b's: a plain push would be accepted
    # and would publish Q again. push must fetch and check first (step 8, P3-A10).
    origin, a, b, leak = two_clones(tmp_path)
    force(origin, a, f"{leak}~1:refs/heads/{BRANCH}")
    commit_files(b, {f"proposals/{P}.md": proposal_text(meta(id=P, state="deferred"))}, "a local move")
    result = proposals(b, "push", rc=1)
    assert STEPS[0] in result.stderr
    assert git(origin, "rev-parse", BRANCH) == git(a, "rev-parse", f"{leak}~1")


def test_a_deleted_origin_branch_is_recreated_by_push(tmp_path: Path) -> None:
    # A deleted branch is not a rewrite (owner, 2026-12-14: "Recreate it"): (d) doesn't apply.
    origin, a, b, leak = two_clones(tmp_path)
    assert git(b, "rev-parse", branchops.ORIGIN_REF) == leak            # an earlier fetch set the tracking ref
    git(origin, "config", "receive.denyDeletes", "false")
    git(a, "push", "-q", "origin", f":refs/heads/{BRANCH}")
    git(origin, "config", "receive.denyDeletes", "true")
    assert "push sends the local one" in proposals(b, "fetch").stdout
    proposals(b, "push")
    assert git(origin, "rev-parse", BRANCH) == git(b, "rev-parse", BRANCH)


def test_only_a_finished_commands_fetch_ref_is_removed(tmp_path: Path) -> None:
    import os
    origin, a, b, leak = two_clones(tmp_path)
    try:                                                     # a pid no process can hold (an exited one may be reused)
        never = int(Path("/proc/sys/kernel/pid_max").read_text()) + 1
    except (OSError, ValueError):
        never = 4194304 + 1
    dead = f"refs/retro-proposals/fetch-{never}-{'d' * 16}"
    live = f"refs/retro-proposals/fetch-{os.getpid()}-{'e' * 16}"            # this test's own process is running
    other = "refs/retro-proposals/not-a-fetch-ref"
    for name in (dead, live, other):
        git(b, "update-ref", name, leak)
    proposals(b, "fetch")
    refs = git(b, "for-each-ref", "--format=%(refname)", "refs/retro-proposals/").splitlines()
    assert dead not in refs and live in refs and other in refs
