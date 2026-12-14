"""#132 decide <id> <state>: the person's moves (AC31, K6, K13)."""
from __future__ import annotations

import itertools
from pathlib import Path

import pytest

from retro_support import branch_files, commit_files, front, init_repo, meta, proposal_text, proposals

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
