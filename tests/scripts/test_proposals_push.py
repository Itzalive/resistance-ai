"""#132 proposals.py push: K8's target check, K5's overlap check and rollback, D9's conflict stop."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, NOW, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin

import branchops  # noqa: E402
import store  # noqa: E402


@pytest.fixture
def pair(tmp_path: Path) -> tuple[Path, Path, Path]:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def run_file(nonce: str, changes: list[str]) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": c, "target": c, "blob": "c" * 40} for c in changes]}
    return store.run_file_name(NOW, nonce), store.render_run(data)


@pytest.mark.parametrize("fetch_url, push_url, same", [
    ("https://token@github.com/o/n.git", "git@github.com:o/n", True),
    ("https://github.com/o/n/", "ssh://git@github.com/o/n.git", True),
    ("https://github.com/o/n.git", "https://github.com/o/other.git", False),
    ("https://github.com/o/n.git", "https://GitHub.com/o/n.git", True),
    ("https://gitlab.com/g/sub/n.git", "git@gitlab.com:g/sub/n.git", True),
    ("https://gitlab.com/g/sub/n.git", "git@gitlab.com:g/n.git", False),
])
def test_token_and_ssh_forms_name_the_same_repository(fetch_url: str, push_url: str, same: bool) -> None:
    a, b = branchops.normalise(fetch_url), branchops.normalise(push_url)
    assert a is not None and b is not None and (a == b) is same


@pytest.mark.parametrize("url", ["https://github.com:8443/o/n.git", "file:///x/y", "not a url", "git@host",
                                 "/srv/git/o/n.git", "./o/n", "../o/n.git", "o/n"])
def test_a_url_that_does_not_parse_refuses(url: str) -> None:
    assert branchops.normalise(url) is None


def test_push_refuses_another_repository(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    git(a, "remote", "set-url", "origin", "https://github.com/o/n.git")
    git(a, "remote", "set-url", "--push", "origin", "https://token@github.com/o/other.git")
    result = proposals(a, "push", rc=2)
    assert "o/n" in result.stderr and "o/other" in result.stderr and "token" not in result.stderr + result.stdout
    assert "https://" not in result.stderr + result.stdout


def test_only_owner_and_name_are_printed(pair) -> None:
    origin, a, _ = pair
    from retro_support import fake_ssh
    git(a, "remote", "set-url", "origin", "ssh://tokenuser@github.com/o/n.git")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    result = proposals(a, "push")
    printed = result.stdout + result.stderr
    assert "target o/n" in printed
    assert "tokenuser" not in printed and "://" not in printed and "@" not in printed


def test_no_variable_or_flag_skips_the_target_check(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    git(a, "remote", "set-url", "--push", "origin", str(tmp_path / "elsewhere.git"))
    for env in ({}, {"RETRO_SKIP_TARGET": "1"}, {"RETRO_TEST": "1"}):
        assert proposals(a, "push", rc=2, env=env).returncode == 2


def test_a_plain_push_sends_local_commits(pair) -> None:
    origin, a, _ = pair
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    proposals(a, "push")
    assert git(origin, "rev-parse", BRANCH) == git(a, "rev-parse", BRANCH)


def test_a_rejected_push_fetches_merges_and_retries_once(pair) -> None:
    origin, a, b = pair
    commit_files(a, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa"))}, "a")
    proposals(a, "push")
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"))}, "b")
    proposals(b, "push")
    files = branch_files(origin)
    assert {"proposals/20261212-aaaaaa.md", "proposals/20261212-bbbbbb.md"} <= set(files)


def test_a_second_rejection_stops_after_one_retry(pair, monkeypatch) -> None:
    calls = []
    real = branchops.push_once

    def always_rejected(root):
        calls.append(1)
        return "rejected"
    monkeypatch.setattr(branchops, "push_once", always_rejected)
    _, a, _ = pair
    with pytest.raises(branchops.BranchError):
        branchops.push(a, before=None)
    assert len(calls) == 2


def test_two_clones_overlap_drops_the_second_run(pair) -> None:
    origin, a, b = pair
    change = "d" * 40
    name, text = run_file("aaaaaaaaaaaaaaaa", [change])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    before = git(b, "rev-parse", BRANCH)
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", [change, "e" * 40])
    commit_files(b, {name_b: text_b}, "run b")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=before)
    assert git(b, "rev-parse", BRANCH) == before
    assert proposals(b, "push").returncode == 0


def test_overlap_rollback_keeps_a_decide_commit(pair) -> None:
    origin, a, b = pair
    change = "d" * 40
    name, text = run_file("aaaaaaaaaaaaaaaa", [change])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    decide = commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "decide")
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", [change])
    commit_files(b, {name_b: text_b}, "run b")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=decide)
    assert git(b, "rev-parse", BRANCH) == decide


def test_the_overlap_check_runs_after_a_merge_too(pair) -> None:
    origin, a, b = pair
    change = "d" * 40
    before = git(b, "rev-parse", BRANCH)
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", [change])
    commit_files(b, {name_b: text_b}, "run b")
    name, text = run_file("aaaaaaaaaaaaaaaa", [change])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=before)
    assert git(b, "rev-parse", BRANCH) == before


def test_a_proposal_conflict_aborts_and_keeps_the_local_move(pair) -> None:
    origin, a, b = pair
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    proposals(a, "push")
    proposals(b, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta(state="rejected"))}, "reject")
    proposals(a, "push")
    local = commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    result = proposals(b, "push", rc=1)
    assert "conflict" in result.stderr and "rejected" in result.stderr and "deferred" in result.stderr
    assert git(b, "rev-parse", BRANCH) == local
    assert '"state": "rejected"' in branch_files(origin)["proposals/20261212-abcdef.md"]


def test_no_command_ever_forces(pair, monkeypatch) -> None:
    """Every git call goes through branchops.git_argv; record them over a fetch, a conflicting push and a rollback."""
    seen: list[list[str]] = []
    real = branchops.git_argv

    def spy(root, *args, **kw):
        seen.append(list(args))
        return real(root, *args, **kw)
    monkeypatch.setattr(branchops, "git_argv", spy)
    origin, a, b = pair
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    branchops.push(a, before=None)
    commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    with pytest.raises(branchops.BranchError):
        branchops.push(b, before=None)
    for args in seen:
        joined = " ".join(args)
        assert "reset" not in args and "-X" not in args and "--force-with-lease" not in joined, args
        if args and args[0] == "push":
            assert not any(arg.startswith("+") for arg in args), args   # a fetch's +refspec into origin/* is fine
        if "--force" in args or "-f" in args:
            assert args[:2] == ["worktree", "remove"], args
    assert seen, "the spy saw no git call: every call must go through branchops.git_argv"


def test_a_hung_remote_stops_within_the_timeout(pair, monkeypatch) -> None:
    import changes
    monkeypatch.setattr(changes, "NETWORK_TIMEOUT", 2)
    _, a, _ = pair
    script = a.parent / "hang.sh"
    script.write_text("#!/bin/sh\nsleep 30\n")
    script.chmod(0o755)
    git(a, "config", "core.sshCommand", str(script))
    git(a, "remote", "set-url", "origin", "ssh://git@github.com/o/n.git")
    import time
    start = time.monotonic()
    with pytest.raises(branchops.BranchError):
        branchops.fetch(a)
    assert time.monotonic() - start < 20


def test_with_no_origin_push_keeps_the_branch_local(tmp_path: Path) -> None:
    solo = init_repo(tmp_path / "solo")
    proposals(solo, "fetch")
    commit_files(solo, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    assert "no origin; the branch stays local" in proposals(solo, "push").stdout


def test_a_push_the_origin_declines_is_reported_and_not_retried(pair, tmp_path: Path) -> None:
    origin, a, _ = pair
    hook = origin / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho 'branch creation restricted' >&2\nexit 1\n")
    hook.chmod(0o755)
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    result = proposals(a, "push", rc=1)
    assert "refused" in result.stderr


# --- checkpoint C2: tests that kill the mutants the plan's tests let through ---------------------------------

def test_push_refuses_the_same_path_on_another_host(pair) -> None:
    origin, a, _ = pair
    git(a, "remote", "set-url", "--push", "origin", "ssh://git@evil.example/o/n.git")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    result = proposals(a, "push", rc=2)
    assert "evil" not in result.stdout + result.stderr
    assert "proposals/20261212-abcdef.md" not in branch_files(origin)


def test_a_second_push_url_to_another_repository_is_refused(pair) -> None:
    origin, a, _ = pair
    git(a, "config", "--add", "remote.origin.pushurl", "ssh://git@github.com/o/n.git")
    git(a, "config", "--add", "remote.origin.pushurl", "ssh://git@github.com/o/other.git")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    result = proposals(a, "push", rc=2)
    assert "o/other" in result.stderr
    assert "proposals/20261212-abcdef.md" not in branch_files(origin)


def test_git_error_details_never_carry_a_url() -> None:
    detail = branchops._detail("x\nfatal: unable to access 'https://tok:secret@github.com/o/n.git/': 403\n")
    assert "://" not in detail and "secret" not in detail and "403" in detail


def test_origins_branch_without_the_marker_stops_the_retry(pair, tmp_path: Path) -> None:
    origin, a, _ = pair
    c = clone(origin, tmp_path / "c")
    git(origin, "config", "receive.denyNonFastForwards", "false")
    git(origin, "config", "receive.denyDeletes", "false")
    git(c, "checkout", "-q", "--orphan", "x")
    git(c, "rm", "-rq", "--cached", ".")
    (c / "other.txt").write_text("not ours")
    git(c, "add", "other.txt")
    git(c, "commit", "-qm", "someone else's branch")
    git(c, "push", "-q", "--force", "origin", f"x:{BRANCH}")   # the fixture's setup, not the code under test
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    # With a's tracking ref the force-push above is a rewrite and D31 (d) refuses first (test_proposals_purge.py);
    # without one (no earlier fetch) the push is rejected and the retry's fetch meets the marker check.
    git(a, "update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
    result = proposals(a, "push", rc=2)
    assert "marker" in result.stderr and "other.txt" in branch_files(origin)


def test_a_local_branch_without_the_marker_is_never_pushed(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    git(a, "checkout", "-q", "--orphan", BRANCH)
    git(a, "rm", "-rq", "--cached", ".")
    (a / "other.txt").write_text("not ours")
    git(a, "add", "other.txt")
    git(a, "commit", "-qm", "someone else's branch")
    git(a, "checkout", "-q", "-f", "main")
    assert "marker" in proposals(a, "push", rc=2).stderr
    assert git(origin, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


def test_two_clones_that_each_created_the_root_merge(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    b = clone(origin, tmp_path / "b")
    proposals(a, "fetch")
    proposals(b, "fetch")   # origin has no branch yet: each clone creates its own root
    commit_files(a, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa"))}, "a")
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"))}, "b")
    proposals(a, "push")
    proposals(b, "push")
    files = branch_files(origin)
    assert {"proposals/20261212-aaaaaa.md", "proposals/20261212-bbbbbb.md", ".retrospective-proposals"} <= set(files)


def test_the_overlap_check_runs_before_a_push_that_would_succeed(pair) -> None:
    origin, a, b = pair
    change = "d" * 40
    name, text = run_file("aaaaaaaaaaaaaaaa", [change])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    proposals(b, "fetch")
    before = git(b, "rev-parse", BRANCH)
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", [change])
    commit_files(b, {name_b: text_b}, "run b")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=before)
    assert git(b, "rev-parse", BRANCH) == before
    assert name_b not in branch_files(origin)


def test_runs_that_cover_different_changes_merge_and_push(pair) -> None:
    origin, a, b = pair
    before = git(b, "rev-parse", BRANCH)
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", ["e" * 40])
    commit_files(b, {name_b: text_b}, "run b")
    name, text = run_file("aaaaaaaaaaaaaaaa", ["d" * 40])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    branchops.push(b, before=before)
    assert {name, name_b} <= set(branch_files(origin))


def _race(monkeypatch, root: Path) -> dict:
    """Another writer (a person's `decide`) moves the proposals branch just before branchops's first update-ref of it."""
    real, state = branchops.git_argv, {}

    def spy(r, *args, **kw):
        if not state and str(r) == str(root) and args[:1] == ("update-ref",) and branchops.REF in args:
            cur = git(root, "rev-parse", "--verify", "--quiet", BRANCH, check=False) or git(root, "rev-parse", "main")
            new = git(root, "commit-tree", git(root, "rev-parse", f"{cur}^{{tree}}"), "-p", cur, "-m", "decide")
            git(root, "update-ref", branchops.REF, new)
            state["moved"] = new
        return real(r, *args, **kw)
    monkeypatch.setattr(branchops, "git_argv", spy)
    return state


def _diverge(a: Path, b: Path) -> None:
    commit_files(a, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa"))}, "a")
    proposals(a, "push")
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"))}, "b")


@pytest.mark.parametrize("case", ["create", "fetch-new", "fetch-ff", "fetch-merge", "push-ff", "push-merge",
                                  "rollback"])
def test_no_ref_move_overwrites_a_concurrent_write(pair, tmp_path: Path, monkeypatch, case: str) -> None:
    origin, a, b = pair
    if case == "create":
        root = init_repo(tmp_path / "solo")
        call = lambda: branchops.fetch(root)
    elif case == "fetch-new":
        root = clone(origin, tmp_path / "c")
        call = lambda: branchops.fetch(root)
    elif case in ("fetch-ff", "push-ff"):
        commit_files(a, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa"))}, "a")
        proposals(a, "push")
        root = b
        call = (lambda: branchops.fetch(b)) if case == "fetch-ff" else (lambda: branchops.push(b, before=None))
    elif case in ("fetch-merge", "push-merge"):
        _diverge(a, b)
        root = b
        call = (lambda: branchops.fetch(b)) if case == "fetch-merge" else (lambda: branchops.push(b, before=None))
    else:
        name, text = run_file("aaaaaaaaaaaaaaaa", ["d" * 40])
        commit_files(a, {name: text}, "run a")
        proposals(a, "push")
        before = git(b, "rev-parse", BRANCH)
        name_b, text_b = run_file("bbbbbbbbbbbbbbbb", ["d" * 40])
        commit_files(b, {name_b: text_b}, "run b")
        root = b
        call = lambda: branchops.push(b, before=before)
    state = _race(monkeypatch, root)
    with pytest.raises(branchops.BranchError):
        call()
    assert state, "no update-ref of the branch ran"
    assert git(root, "rev-parse", BRANCH) == state["moved"]
