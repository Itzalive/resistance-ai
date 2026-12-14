"""#132 D30: one stale run commit undone by a new commit (branchops.revert_run, run_commit, local_only)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, NOW, commit_files, front, git, init_repo, meta, proposal_text, proposals

import branchops  # noqa: E402
import store  # noqa: E402

D, E = "d" * 40, "e" * 40
X, Y, Z = "20261212-aaaaaa", "20261212-bbbbbb", "20261212-cccccc"
G = "g-00000001"


def run_text(nonce: str, covered: list[str], ran_by: str | None = "schedule", **extra: object) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": c, "target": c, "blob": "f" * 40} for c in covered], **extra}
    if ran_by:
        data["ran_by"] = ran_by
    return store.run_file_name(NOW, nonce), store.render_run(data)


def prop(pid: str, **fields: object) -> str:
    return proposal_text(meta(id=pid, **fields))


R_NAME, R_TEXT = run_text("1" * 16, [D, E])


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    commit_files(r, {f"proposals/{X}.md": prop(X)}, "X, pushed earlier")
    return r


def record_commit(repo: Path, extra: dict | None = None) -> str:
    """A stale run's single record commit: its run file, a new proposal Y, a new group, and evidence on X."""
    files = {R_NAME: R_TEXT, f"proposals/{Y}.md": prop(Y), f"groups/{G}/label": "cache bugs",
             f"groups/{G}/0123456789ab-1": "", f"proposals/{X}.md": prop(X, items=["80", "93", "99"])}
    files.update(extra or {})
    return commit_files(repo, files, "record")


def tree(repo: Path, rev: str) -> dict[str, str]:
    return {n: git(repo, "show", f"{rev}:{n}") for n in git(repo, "ls-tree", "-r", "--name-only", rev).splitlines()}


def revert(repo: Path, origin_ref: str | None = None) -> str:
    return branchops.revert_run(repo, git(repo, "rev-parse", BRANCH), R_NAME, origin_ref=origin_ref,
                                message="revert stale run (D30)")


def theirs(repo: Path, files: dict) -> None:
    """A stand-in for origin's tip: the branch as pushed, plus `files`."""
    git(repo, "branch", "theirs", git(repo, "rev-parse", BRANCH))
    commit_files(repo, files, "origin moved on", ref="theirs")
    git(repo, "update-ref", branchops.ORIGIN_REF, "theirs")


def test_a_run_commit_is_undone_and_a_later_decide_stays(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"proposals/{X}.md": prop(X, items=["80", "93", "99"], state="deferred")}, "decide X")
    commit_files(repo, {f"proposals/{Z}.md": prop(Z)}, "an unrelated later commit")
    tip = git(repo, "rev-parse", BRANCH)
    new = revert(repo)
    assert git(repo, "rev-parse", BRANCH) == tip and git(repo, "rev-parse", f"{new}^") == tip   # no ref moves
    files = tree(repo, new)
    assert R_NAME not in files and f"proposals/{Y}.md" not in files and not any(n.startswith("groups/") for n in files)
    x = front(files[f"proposals/{X}.md"])
    assert x["state"] == "deferred" and x["items"] == ["80", "93"] and f"proposals/{Z}.md" in files
    assert Y not in files["INDEX.md"] and X in files["INDEX.md"] and "## deferred" in files["INDEX.md"]


def test_an_added_path_origin_holds_takes_origins_content(repo: Path) -> None:
    theirs(repo, {f"proposals/{Y}.md": prop(Y, owner="origin-owner"), f"groups/{G}/label": "origin label",
                  f"groups/{G}/0123456789ab-2": ""})
    record_commit(repo)
    files = tree(repo, revert(repo, branchops.ORIGIN_REF))
    assert front(files[f"proposals/{Y}.md"])["owner"] == "origin-owner"
    assert files[f"groups/{G}/label"] == "origin label"
    assert f"groups/{G}/0123456789ab-1" not in files     # the run's own text id, which origin lacks
    assert f"groups/{G}/0123456789ab-2" not in files     # origin's arrives with the merge, not the revert


def test_a_later_commit_under_an_added_path_stops(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"groups/{G}/0123456789ab-7": ""}, "a later commit adds a text to the run's group")
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert err.value.code == 1 and f"groups/{G}" in err.value.message and "later local commits" in err.value.message


def test_a_later_text_in_a_group_origin_also_holds_stops(repo: Path) -> None:
    """With origin's label restored the group would still read, so only the later-commit rule stops this."""
    theirs(repo, {f"groups/{G}/label": "cache bugs", f"groups/{G}/0123456789ab-2": ""})
    record_commit(repo)
    commit_files(repo, {f"groups/{G}/0123456789ab-7": ""}, "a later commit adds a text to the run's group")
    with pytest.raises(branchops.BranchError) as err:
        revert(repo, branchops.ORIGIN_REF)
    assert f"groups/{G}" in err.value.message and "later local commits" in err.value.message


def test_a_later_move_of_an_added_proposal_stops_naming_it(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"proposals/{Y}.md": prop(Y, state="rejected")}, "decide Y")
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert Y in err.value.message


def test_a_conflicting_change_stops_naming_the_proposal(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"proposals/{X}.md": prop(X, items=["80", "93", "98"])}, "another edit of the same lines")
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert X in err.value.message and "D30" in err.value.message


def test_the_runs_own_supersedes_appends_are_undone_with_it(repo: Path) -> None:
    record_commit(repo, {R_NAME: run_text("1" * 16, [D, E], ran_by="person")[1]})
    other = "runs/20261212T100000Z-abcdef-retro-of-retros.md"
    appended = run_text("1" * 16, [D, E], ran_by="person", supersedes=[{"run": other, "changes": [D]}])[1]
    commit_files(repo, {R_NAME: appended}, "supersede (D30)")
    files = tree(repo, revert(repo))
    assert R_NAME not in files and f"proposals/{Y}.md" not in files


@pytest.mark.parametrize("case, rule", [
    pytest.param(case, rule, id=case) for case, rule in [
        ("outside", "outside the branch's layout"), ("two-run-files", "more than one run file"),
        ("merge", "a merge adds it"), ("two-adds", "more than one local commit adds it")]])
def test_no_single_record_commit_stops(repo: Path, case: str, rule: str, monkeypatch) -> None:
    if case == "outside":
        record_commit(repo, {"notes.txt": "not the branch's"})
    elif case == "two-run-files":
        record_commit(repo, dict([run_text("2" * 16, [D])]))
    elif case == "merge":
        tip, root = git(repo, "rev-parse", BRANCH), git(repo, "rev-list", "--max-parents=0", BRANCH)
        recorded = record_commit(repo)
        merge = git(repo, "commit-tree", f"{recorded}^{{tree}}", "-p", tip, "-p", root, "-m", "a merge adds it")
        git(repo, "update-ref", f"refs/heads/{BRANCH}", merge)
    else:
        record_commit(repo)
        commit_files(repo, {R_NAME: None}, "removed")
        commit_files(repo, {R_NAME: R_TEXT}, "added again")
    seen: list[list[str]] = []
    real = branchops.git_argv
    monkeypatch.setattr(branchops, "git_argv", lambda root, *args, **kw: seen.append(list(args)) or real(root, *args, **kw))
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert "run commit can't be found" in err.value.message and rule in err.value.message
    assert not any("notes.txt" in arg for args in seen for arg in args)   # trust row 14: never a git argument


@pytest.mark.parametrize("path", ["proposals/notes.txt", "groups/g-00000001/notes", "runs/notes.md",
                                  "proposals/sub/20261212-cccccc.md"])
def test_a_path_outside_the_layout_patterns_stops(repo: Path, path: str, monkeypatch) -> None:
    record_commit(repo, {path: "x"})
    seen: list[list[str]] = []
    real = branchops.git_argv
    monkeypatch.setattr(branchops, "git_argv", lambda root, *args, **kw: seen.append(list(args)) or real(root, *args, **kw))
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert "run commit can't be found" in err.value.message
    assert not any(path in arg for args in seen for arg in args)


def test_index_keeps_a_filed_proposal_after_a_revert(repo: Path) -> None:
    (repo / ".claude").mkdir()
    (repo / ".claude" / "resistance-engine.json").write_text('{"issue_tracker": "github"}', encoding="utf-8")
    commit_files(repo, {f"proposals/{Z}.md": prop(Z, state="accepted", issue="12")}, "Z, filed as issue 12")
    record_commit(repo)
    index = tree(repo, revert(repo))["INDEX.md"]
    assert Z in index and "## accepted" in index


def test_a_deleted_unjudged_marker_comes_back(repo: Path) -> None:
    commit_files(repo, {"groups/g-00000002/label": "older", "groups/g-00000002/0123456789ab-5": "",
                        "groups/g-00000002/unjudged": ""}, "an earlier run left it unjudged")
    record_commit(repo, {"groups/g-00000002/unjudged": None})
    assert "groups/g-00000002/unjudged" in tree(repo, revert(repo))


def test_a_restored_file_the_reader_would_skip_stops(repo: Path) -> None:
    theirs(repo, {f"proposals/{Y}.md": "not a proposal"})
    record_commit(repo)
    before = git(repo, "rev-parse", BRANCH)
    with pytest.raises(branchops.BranchError) as err:
        revert(repo, branchops.ORIGIN_REF)
    assert err.value.code == 1 and Y in err.value.message and git(repo, "rev-parse", BRANCH) == before


@pytest.mark.parametrize("case, expected", [("never", True), ("on-tip", False), ("pushed-then-deleted", False),
                                            ("no-origin", True)])
def test_local_only(repo: Path, case: str, expected: bool) -> None:
    record_commit(repo)
    if case == "on-tip":
        git(repo, "update-ref", branchops.ORIGIN_REF, BRANCH)
    elif case == "pushed-then-deleted":
        theirs(repo, {R_NAME: None})
    elif case == "never":
        git(repo, "update-ref", branchops.ORIGIN_REF, f"{BRANCH}~1")
    assert branchops.local_only(repo, R_NAME) is expected


def test_local_only_sees_an_add_on_a_merged_side_line(repo: Path) -> None:
    """Pushed, then deleted on a line origin merged: history simplification must not hide the add (--full-history)."""
    record_commit(repo)
    git(repo, "branch", "side", BRANCH)
    commit_files(repo, {R_NAME: None}, "drop-run on another clone", ref="side")
    git(repo, "branch", "main2", f"{BRANCH}~1")
    commit_files(repo, {f"proposals/{Z}.md": prop(Z)}, "origin's other line", ref="main2")
    merged = git(repo, "merge-tree", "--write-tree", "main2", "side").splitlines()[0]
    parents = ["-p", git(repo, "rev-parse", "main2"), "-p", git(repo, "rev-parse", "side")]
    merge = git(repo, "commit-tree", merged, *parents, "-m", "merge")
    git(repo, "update-ref", branchops.ORIGIN_REF, merge)
    assert branchops.local_only(repo, R_NAME) is False


def _merge_onto_tip(repo: Path, other: str, files: dict) -> None:
    """A merge commit of the local tip and `other` whose tree is the tip's plus `files`."""
    tip = git(repo, "rev-parse", BRANCH)
    git(repo, "branch", "tmp", tip)
    tree = git(repo, "rev-parse", f"{commit_files(repo, files, 'tree', ref='tmp')}^{{tree}}")
    merge = git(repo, "commit-tree", tree, "-p", tip, "-p", git(repo, "rev-parse", other), "-m", "merge")
    git(repo, "update-ref", f"refs/heads/{BRANCH}", merge)


def test_a_later_merge_that_moves_an_added_proposal_stops(repo: Path) -> None:
    record_commit(repo)
    git(repo, "branch", "other", f"{BRANCH}~1")
    commit_files(repo, {f"proposals/{Z}.md": prop(Z)}, "origin's line", ref="other")
    _merge_onto_tip(repo, "other", {f"proposals/{Z}.md": prop(Z), f"proposals/{Y}.md": prop(Y, state="deferred")})
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert Y in err.value.message


def test_a_clean_merge_of_origins_files_under_an_added_group_does_not_stop(repo: Path) -> None:
    record_commit(repo)
    git(repo, "branch", "other", f"{BRANCH}~1")
    commit_files(repo, {f"groups/{G}/label": "cache bugs", f"groups/{G}/0123456789ab-2": ""}, "origin's", ref="other")
    _merge_onto_tip(repo, "other", {f"groups/{G}/0123456789ab-2": ""})
    git(repo, "update-ref", branchops.ORIGIN_REF, "other")
    files = tree(repo, revert(repo, branchops.ORIGIN_REF))
    assert f"groups/{G}/0123456789ab-2" in files and f"groups/{G}/0123456789ab-1" not in files
    assert R_NAME not in files and f"proposals/{Y}.md" not in files
