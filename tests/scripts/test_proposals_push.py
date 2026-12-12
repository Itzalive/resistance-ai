"""#132 proposals.py push: K8's target check, K5's overlap check and rollback, D9's conflict stop."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from retro_support import BRANCH, NOW, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin

import branchops  # noqa: E402
import store  # noqa: E402


@pytest.fixture(autouse=True)
def hermetic_git(monkeypatch) -> None:
    """In-process branchops calls drop config injected through the environment, as retro_support's ENV does for
    subprocesses (a sandbox's url.*.insteadOf would send ssh://git@github.com/o/n.git to a real host)."""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "0")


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


@pytest.mark.parametrize("url", ["https://github.com:8443/o/n.git", "file:///x/y", "not a url", "git@host"])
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
