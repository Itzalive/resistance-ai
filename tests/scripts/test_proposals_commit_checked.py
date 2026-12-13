"""#132 P2-A14: nothing a later read would skip is ever committed to the branch."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import BRANCH, NOW, commit_files, git, init_repo, meta, proposal_text, proposals
from retro_support import hermetic_git  # noqa: F401  (autouse: branchops runs git in-process)

import branchops  # noqa: E402


def bad_history() -> list[dict]:
    return [{"date": NOW, "from": None, "to": "proposed", "by": "routine", "reason": "a\x07", "items_at": 1}]


@pytest.mark.parametrize("name, text", [
    ("proposals/20261212-abcdef.md", proposal_text(meta(history=bad_history()))),
    ("runs/20261212T000000Z-abcdef-retro-of-retros.md", "---\n{}\n---\n"),
    ("groups/g-00000001/0123456789ab-1", ""),          # a group folder with no label
])
def test_a_file_the_reader_would_skip_is_never_committed(tmp_path: Path, name: str, text: str) -> None:
    repo = init_repo(tmp_path / "repo")
    proposals(repo, "fetch")
    before = git(repo, "rev-parse", BRANCH)
    with branchops.worktree(repo) as wt:
        (wt / name).parent.mkdir(parents=True, exist_ok=True)
        (wt / name).write_text(text, encoding="utf-8")
        git(wt, "add", "-A")
        with pytest.raises(branchops.BranchError) as err:
            branchops.commit_checked(wt, "bad", tracker=None)
    assert err.value.code == 1 and name.split("/")[1][:10] in str(err.value)
    assert git(repo, "rev-parse", BRANCH) == before


def test_a_bad_file_already_on_the_branch_does_not_block_a_good_commit(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "repo")
    proposals(repo, "fetch")
    commit_files(repo, {"proposals/20261212-bad000.md": "not a proposal"}, "someone pushed junk")
    before = git(repo, "rev-parse", BRANCH)
    with branchops.worktree(repo) as wt:
        (wt / "proposals" / "20261212-abcdef.md").write_text(proposal_text(meta()), encoding="utf-8")
        git(wt, "add", "-A")
        branchops.commit_checked(wt, "good", tracker=None)
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"
    assert git(repo, "show", f"{BRANCH}:proposals/20261212-bad000.md") == "not a proposal"


def test_a_good_file_is_committed(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "repo")
    proposals(repo, "fetch")
    before = git(repo, "rev-parse", BRANCH)
    with branchops.worktree(repo) as wt:
        (wt / "proposals").mkdir(exist_ok=True)
        (wt / "proposals" / "20261212-abcdef.md").write_text(proposal_text(meta()), encoding="utf-8")
        git(wt, "add", "-A")
        branchops.commit_checked(wt, "good", tracker=None)
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"


def test_a_proposal_with_an_issue_is_committed_with_its_tracker(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "repo")
    (repo / ".claude").mkdir()
    (repo / ".claude" / "resistance-engine.json").write_text('{"issue_tracker": "github"}', encoding="utf-8")
    proposals(repo, "fetch")
    before = git(repo, "rev-parse", BRANCH)
    assert branchops.tracker(repo) == "github"
    with branchops.worktree(repo) as wt:
        (wt / "proposals").mkdir(exist_ok=True)
        (wt / "proposals" / "20261212-abcdef.md").write_text(
            proposal_text(meta(state="accepted", issue="12")), encoding="utf-8")
        git(wt, "add", "-A")
        with pytest.raises(branchops.BranchError):                  # with no tracker, an issue is malformed
            branchops.commit_checked(wt, "no tracker", tracker=None)
        branchops.commit_checked(wt, "filed", tracker=branchops.tracker(repo))
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"
