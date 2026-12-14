"""#132 decide <id> <state>: the person's moves (AC31, K6, K13)."""
from __future__ import annotations

import itertools
import os
from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, branch_files, commit_files, front, git, init_repo, meta, proposal_text, proposals

import branchops  # noqa: E402
import store  # noqa: E402

STATES = ["proposed", "deferred", "rejected", "accepted", "archived"]
ALLOWED = {("proposed", "accepted"), ("proposed", "rejected"), ("proposed", "deferred"),
           ("deferred", "accepted"), ("deferred", "rejected"), ("deferred", "deferred")} | \
          {(s, "archived") for s in STATES}
PID = "20261212-abcdef"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    return r


def put(repo: Path, state: str) -> None:
    commit_files(repo, {f"proposals/{PID}.md": proposal_text(meta(state=state))}, f"set {state}")


def reason(tmp_path: Path, text: str = "Not worth it now.") -> Path:
    path = tmp_path / "reason.txt"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize("start, to", list(itertools.product(STATES, STATES)))
def test_exactly_the_section_1_moves_are_allowed(repo: Path, tmp_path: Path, start: str, to: str) -> None:
    put(repo, start)
    args = ["decide", PID, to] + ([] if to == "accepted" else ["--reason-file", str(reason(tmp_path))])
    result = proposals(repo, *args, rc=None)
    state = front(branch_files(repo)[f"proposals/{PID}.md"])["state"]
    if (start, to) in ALLOWED:
        assert result.returncode == 0, result.stderr
        assert state == to
    else:
        assert result.returncode == 2 and state == start


@pytest.mark.parametrize("to", ["rejected", "deferred", "archived"])
def test_every_move_but_accepted_needs_a_reason_file(repo: Path, to: str) -> None:
    put(repo, "proposed")
    result = proposals(repo, "decide", PID, to, rc=2)
    assert "reason" in result.stderr


def test_the_move_is_appended_to_history(repo: Path, tmp_path: Path) -> None:
    put(repo, "proposed")
    proposals(repo, "decide", PID, "rejected", "--reason-file", str(reason(tmp_path)))
    history = front(branch_files(repo)[f"proposals/{PID}.md"])["history"]
    assert history[-1]["from"] == "proposed" and history[-1]["to"] == "rejected" and history[-1]["by"] == "person"
    assert history[-1]["reason"] == "Not worth it now." and history[-1]["items_at"] == 2
    assert len(history) == 2


def test_a_crlf_reason_is_stored_with_plain_newlines(repo: Path, tmp_path: Path) -> None:
    put(repo, "proposed")
    path = tmp_path / "crlf.txt"
    path.write_bytes(b"First line.\r\nSecond line.\rThird." + b"x" * 2100)
    proposals(repo, "decide", PID, "rejected", "--reason-file", str(path))
    text = front(branch_files(repo)[f"proposals/{PID}.md"])["history"][-1]["reason"]
    assert text.startswith("First line.\nSecond line.\nThird.") and "\r" not in text and len(text) == 2000


def test_accepted_prints_the_draft_and_files_nothing(repo: Path, monkeypatch) -> None:
    put(repo, "proposed")
    out = proposals(repo, "decide", PID, "accepted").stdout
    assert PID in out and "skills/a/SKILL.md" in out and "Body" not in out
    assert front(branch_files(repo)[f"proposals/{PID}.md"])["issue"] is None


def test_a_reason_with_a_secret_is_refused(repo: Path, tmp_path: Path) -> None:
    put(repo, "proposed")
    result = proposals(repo, "decide", PID, "rejected", "--reason-file",
                       str(reason(tmp_path, "see ghp_" + "a1" * 18)), rc=2)
    assert "K18" in result.stderr and "ghp_" not in result.stderr


@pytest.mark.parametrize("bad", ["../x", "20261212-ABCDEF", "x"])
def test_a_bad_id_is_refused_before_any_read(repo: Path, bad: str) -> None:
    result = proposals(repo, "decide", bad, "archived", "--reason-file", "/dev/null", rc=2)
    assert "id" in result.stderr


def test_a_missing_proposal_is_reported(repo: Path, tmp_path: Path) -> None:
    result = proposals(repo, "decide", PID, "archived", "--reason-file", str(reason(tmp_path)), rc=2)
    assert "no proposal" in result.stderr


def test_a_bad_id_is_refused_before_the_checkout_is_found(tmp_path: Path) -> None:
    # Trust row 2: argparse checks the id before proposals.py looks for a checkout, so outside any git checkout the
    # refusal is still the id's, never "not inside a git checkout".
    outside = tmp_path / "not-a-checkout"
    outside.mkdir()
    result = proposals(outside, "decide", "../x", "archived", "--reason-file", "/dev/null", rc=2)
    assert "not a proposal id" in result.stderr and "../x" not in result.stderr


def test_accepted_runs_no_tracker_command(repo: Path, tmp_path: Path) -> None:
    # K6: decide accepted only records the move and prints the draft; no tracker CLI or curl is run.
    bin_dir, called = tmp_path / "bin", tmp_path / "called"
    bin_dir.mkdir()
    for tool in ("gh", "glab", "jira", "linear", "bd", "curl"):
        (bin_dir / tool).write_text(f"#!/bin/sh\necho {tool} >> '{called}'\n")
        (bin_dir / tool).chmod(0o755)
    put(repo, "proposed")
    proposals(repo, "decide", PID, "accepted", env={"PATH": f"{bin_dir}:{os.environ['PATH']}"})
    assert not called.exists()


def test_a_newer_format_elsewhere_stops_decide(repo: Path, tmp_path: Path) -> None:
    # AC28: every write stops on a newer format, even in a file decide doesn't move.
    put(repo, "proposed")
    other = "20261212-cccccc"
    commit_files(repo, {f"proposals/{other}.md": proposal_text(meta(id=other, version=99))}, "newer")
    before = git(repo, "rev-parse", BRANCH)
    result = proposals(repo, "decide", PID, "rejected", "--reason-file", str(reason(tmp_path)), rc=2)
    assert "newer format" in result.stderr and git(repo, "rev-parse", BRANCH) == before


def test_commit_proposals_moves_the_branch_only_from_before(repo: Path) -> None:
    # A person's write never overwrites a concurrent one: the ref moves only while it is still `before`.
    put(repo, "proposed")
    put(repo, "deferred")
    old = git(repo, "rev-parse", f"{BRANCH}^")
    tip = git(repo, "rev-parse", BRANCH)
    found = store.read_branch(repo, tip).proposals[PID]
    with pytest.raises(branchops.BranchError):
        branchops.commit_proposals(repo, [store.Proposal({**found.meta, "state": "archived"}, found.body)],
                                   "decide", before=old)
    assert git(repo, "rev-parse", BRANCH) == tip


def test_commit_proposals_refuses_what_a_read_would_skip(repo: Path) -> None:
    # P3-A6: the write goes through commit_checked, so a proposal a later read would skip is never committed.
    put(repo, "proposed")
    tip = git(repo, "rev-parse", BRANCH)
    found = store.read_branch(repo, tip).proposals[PID]
    bad = {**found.meta, "history": [*found.meta["history"], {"date": "not a date", "from": "proposed",
                                                            "to": "archived", "by": "person", "reason": "x",
                                                            "items_at": 2}]}
    with pytest.raises(branchops.BranchError) as error:
        branchops.commit_proposals(repo, [store.Proposal(bad, found.body)], "decide", before=tip)
    assert "nothing was committed" in error.value.message and git(repo, "rev-parse", BRANCH) == tip


def test_a_branch_without_the_marker_is_not_written(repo: Path, tmp_path: Path) -> None:
    put(repo, "proposed")
    commit_files(repo, {store.MARKER: None}, "no marker")
    before = git(repo, "rev-parse", BRANCH)
    result = proposals(repo, "decide", PID, "rejected", "--reason-file", str(reason(tmp_path)), rc=2)
    assert "marker" in result.stderr and git(repo, "rev-parse", BRANCH) == before


@pytest.mark.parametrize("text", ["", "   ", " \n\t\r\n "], ids=["empty", "spaces", "mixed"])
def test_a_blank_reason_is_refused(repo: Path, tmp_path: Path, text: str) -> None:
    put(repo, "proposed")
    before = git(repo, "rev-parse", BRANCH)
    result = proposals(repo, "decide", PID, "rejected", "--reason-file", str(reason(tmp_path, text)), rc=2)
    assert "blank" in result.stderr
    assert git(repo, "rev-parse", BRANCH) == before
