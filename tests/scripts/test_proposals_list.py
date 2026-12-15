"""#132 proposals.py list: ids, states, kinds, counts and targets only; read-side reports (AC28-AC30, AC41, AC43)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import BRANCH, commit_files, git, hermetic_git, init_repo, meta, proposal_text, proposals  # noqa: F401


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    commit_files(r, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa", state="rejected"), "SECRET BODY\n"),
                     "proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"), "OTHER BODY\n")}, "two")
    return r


def test_list_prints_no_body_text(repo: Path) -> None:
    out = proposals(repo, "list").stdout
    assert "20261212-aaaaaa rejected rule items=2 changes=2 skills/a/SKILL.md" in out
    assert "20261212-bbbbbb proposed rule items=2 changes=2 skills/a/SKILL.md" in out
    assert "BODY" not in out and "Invalidate" not in out


def test_list_filters_by_state(repo: Path) -> None:
    out = proposals(repo, "list", "--state", "rejected").stdout
    assert "20261212-aaaaaa" in out and "20261212-bbbbbb" not in out


def test_a_malformed_or_oversized_file_is_reported_and_left_unchanged(repo: Path) -> None:
    commit_files(repo, {"proposals/20261212-cccccc.md": "not front matter",
                        "proposals/20261212-dddddd.md": proposal_text(meta(id="20261212-dddddd"), "x" * 21000)}, "bad")
    before = git(repo, "rev-parse", BRANCH)
    out = proposals(repo, "list")
    assert "20261212-cccccc" in out.stderr and "20261212-dddddd" in out.stderr
    assert git(repo, "rev-parse", BRANCH) == before


def test_a_bad_id_or_issue_reaches_nothing(repo: Path) -> None:
    commit_files(repo, {"proposals/x.md": proposal_text(meta(id="../x")),
                        "proposals/20261212-eeeeee.md": proposal_text(meta(id="20261212-eeeeee", issue="1;rm"))}, "bad")
    result = proposals(repo, "list")
    assert "../x" not in result.stdout and "1;rm" not in result.stdout + result.stderr
    assert "20261212-eeeeee" in result.stderr


def test_a_rewritten_history_is_reported(repo: Path) -> None:
    m = meta(id="20261212-bbbbbb")
    m["history"] = [dict(m["history"][0], reason="edited")]
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(m)}, "rewrite")
    result = proposals(repo, "list")
    assert "history" in result.stderr and "20261212-bbbbbb" in result.stderr


def test_a_merge_that_keeps_both_moves_is_not_a_rewrite(repo: Path) -> None:
    base = meta(id="20261212-bbbbbb")
    git(repo, "branch", "side", BRANCH)
    left = dict(base, state="deferred", history=base["history"] + [{"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "l", "items_at": 2}])
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(left)}, "left")
    right = dict(base, state="rejected", history=base["history"] + [{"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "r", "items_at": 2}])
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(right)}, "right", ref="side")
    merged = dict(left, history=left["history"] + [dict(right["history"][-1], superseded=True)])
    wt = repo.parent / "merge-wt"
    git(repo, "worktree", "add", "-q", str(wt), BRANCH)
    git(wt, "merge", "--no-ff", "--no-commit", "side", check=False)
    (wt / "proposals" / "20261212-bbbbbb.md").write_text(proposal_text(merged))
    git(wt, "add", "-A")
    git(wt, "commit", "-qm", "resolve")
    git(repo, "worktree", "remove", "--force", str(wt))
    assert "history" not in proposals(repo, "list").stderr


def test_a_newer_version_stops_writes_but_list_still_reads(repo: Path) -> None:
    commit_files(repo, {"proposals/20261212-ffffff.md": proposal_text(meta(id="20261212-ffffff", version=2))}, "v2")
    result = proposals(repo, "list")
    assert "upgrade" in result.stderr
    assert "20261212-bbbbbb" in result.stdout


def _two_entries(**last: object) -> dict:
    m = meta(id="20261212-bbbbbb", state="deferred")
    m["history"] = m["history"] + [{"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "deferred",
                                    "by": "person", "reason": "later", "items_at": 2, **last}]
    return m


@pytest.mark.parametrize("how", ["earlier-entry-edited", "superseded-entry-inserted"])
def test_a_rewrite_of_an_earlier_entry_is_reported(repo: Path, how: str) -> None:
    m = _two_entries()
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(m)}, "a move")
    first, last = m["history"]
    if how == "earlier-entry-edited":
        m["history"] = [dict(first, reason="edited"), last]
    else:
        m["history"] = [first, dict(last, date="2026-12-12T10:30:00Z", superseded=True), last]
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(m)}, "rewrite")
    result = proposals(repo, "list")
    assert "history" in result.stderr and "20261212-bbbbbb" in result.stderr


def test_a_merge_that_keeps_origins_move_and_supersedes_the_local_one_is_not_a_rewrite(repo: Path) -> None:
    base = meta(id="20261212-bbbbbb")
    git(repo, "branch", "side", BRANCH)
    local = {"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "l",
             "items_at": 2}
    theirs = {"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "r",
              "items_at": 2}
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(dict(base, state="deferred",
                                                                          history=base["history"] + [local]))}, "local")
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(dict(base, state="rejected",
                                                                          history=base["history"] + [theirs]))},
                 "origin", ref="side")
    merged = dict(base, state="rejected", history=base["history"] + [dict(local, superseded=True), theirs])
    wt = repo.parent / "merge-wt2"
    git(repo, "worktree", "add", "-q", str(wt), BRANCH)
    git(wt, "merge", "--no-ff", "--no-commit", "side", check=False)
    (wt / "proposals" / "20261212-bbbbbb.md").write_text(proposal_text(merged))
    git(wt, "add", "-A")
    git(wt, "commit", "-qm", "resolve, taking origin's")
    git(repo, "worktree", "remove", "--force", str(wt))
    assert "history" not in proposals(repo, "list").stderr
