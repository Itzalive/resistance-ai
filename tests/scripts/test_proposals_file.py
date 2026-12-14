"""#132 file <id>: one filing, an allowlist body, opt-in by tracker_comments (AC32, K6, K7)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import branch_files, commit_files, front, init_repo, meta, proposal_text, proposals

PID = "20261212-abcdef"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    (r / ".claude").mkdir()
    (r / ".claude" / "resistance-engine.json").write_text(json.dumps({"issue_tracker": "github", "tracker_comments": True}))
    proposals(r, "fetch")
    commit_files(r, {f"proposals/{PID}.md": proposal_text(meta(state="accepted"), "PRIVATE BODY\n")}, "accepted")
    return r


def test_the_draft_holds_only_the_allowlist(repo: Path, tmp_path: Path) -> None:
    out_file = tmp_path / "issue.md"
    out = proposals(repo, "file", PID, "--draft", str(out_file)).stdout
    body = out_file.read_text()
    assert body.splitlines() == [f"id: {PID}", "kind: rule", "target: skills/a/SKILL.md", "items: 2", "changes: 2",
                                 f"proposal: retrospective-proposals:proposals/{PID}.md"]
    assert "retrospective-proposals:proposals/20261212-abcdef.md" in body
    assert "PRIVATE" not in body + out and "maintainer" not in body


def test_the_draft_title_is_written_beside_the_body(repo: Path, tmp_path: Path) -> None:
    out_file = tmp_path / "issue.md"
    out = proposals(repo, "file", PID, "--draft", str(out_file)).stdout
    title = f"retro proposal {PID}: rule for skills/a/SKILL.md"
    assert (tmp_path / "issue.md.title").read_text().strip() == title
    assert title in out


def test_recording_the_issue_sets_it_once(repo: Path) -> None:
    proposals(repo, "file", PID, "--issue", "123")
    assert front(branch_files(repo)[f"proposals/{PID}.md"])["issue"] == "123"


def test_a_second_file_is_refused(repo: Path, tmp_path: Path) -> None:
    proposals(repo, "file", PID, "--issue", "123")
    assert "already" in proposals(repo, "file", PID, "--issue", "124", rc=2).stderr
    assert "already" in proposals(repo, "file", PID, "--draft", str(tmp_path / "x.md"), rc=2).stderr


@pytest.mark.parametrize("bad", ["12a", "1;rm", "../1", ""])
def test_a_bad_issue_id_is_refused(repo: Path, bad: str) -> None:
    assert "pattern" in proposals(repo, "file", PID, "--issue", bad, rc=2).stderr


@pytest.mark.parametrize("case", ["no-tracker", "none", "comments-off"])
def test_file_refuses_without_a_tracker_or_opt_in(repo: Path, tmp_path: Path, case: str) -> None:
    config = {"no-tracker": {}, "none": {"issue_tracker": "none", "tracker_comments": True},
              "comments-off": {"issue_tracker": "github"}}[case]
    (repo / ".claude" / "resistance-engine.json").write_text(json.dumps(config))
    said = {"no-tracker": "issue_tracker", "none": "issue_tracker", "comments-off": "tracker_comments"}[case]
    result = proposals(repo, "file", PID, "--draft", str(tmp_path / "x.md"), rc=2)
    assert said in result.stderr and not (tmp_path / "x.md").exists()


def test_only_accepted_proposals_are_filed(repo: Path, tmp_path: Path) -> None:
    commit_files(repo, {f"proposals/{PID}.md": proposal_text(meta(state="proposed"))}, "back")
    assert "accepted" in proposals(repo, "file", PID, "--draft", str(tmp_path / "x.md"), rc=2).stderr


def test_jira_ids_follow_the_tracker_pattern(repo: Path) -> None:
    (repo / ".claude" / "resistance-engine.json").write_text(json.dumps({"issue_tracker": "jira", "tracker_comments": True}))
    proposals(repo, "file", PID, "--issue", "RE-42")
    assert front(branch_files(repo)[f"proposals/{PID}.md"])["issue"] == "RE-42"
