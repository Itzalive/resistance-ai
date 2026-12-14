"""#132 drop-run <run file>: the person's way out of a D30 stop (AC59)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals,
                           with_origin)

import branchops  # noqa: E402
import store  # noqa: E402

D, E = "d" * 40, "e" * 40
Y = "20261212-bbbbbb"


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def run_file(nonce: str, covered: list[str], ran_by: str = "schedule") -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW, "ran_by": ran_by,
            "covered": [{"change": c, "target": c, "blob": "f" * 40} for c in covered]}
    return store.run_file_name(NOW, nonce), store.render_run(data)


R_NAME, R = run_file("1" * 16, [D, E])
P_NAME, P = run_file("2" * 16, [D, E], "person")
S_NAME, S = run_file("3" * 16, [D])
Q_NAME, Q = run_file("4" * 16, [D], "person")
QE_NAME, QE = run_file("5" * 16, [E], "person")


def origin_gets(a: Path, name: str, text: str) -> None:
    commit_files(a, {name: text}, "origin's run")
    git(a, "push", "-q", "origin", BRANCH)


def covering(repo: Path, change: str) -> list[str]:
    runs = store.read_branch(repo, BRANCH).runs
    return sorted(n for n, entries in store.effective_covered(runs).items() if change in [e["change"] for e in entries])


@pytest.mark.parametrize("bad", ["../x", "runs/x.md", "runs/../proposals/20261212-abcdef.md", "",
                                 "runs/20261212T100000Z-abcdef-retro-of-retros.part-1.md"])   # D32: a part name
def test_a_bad_name_exits_2_before_any_git_call(bad: str, monkeypatch, tmp_path: Path, capsys) -> None:
    import proposals as cli
    calls: list = []
    real = subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: calls.append(a) or real(*a, **k))
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as stop:
        cli.main(["drop-run", bad])
    assert stop.value.code == 2 and calls == []
    err = capsys.readouterr().err
    assert "drop-run takes a run file name" in err and (bad == "" or bad not in err)     # never echoed


def test_a_stop_has_a_way_out(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    proposals(b, "push", rc=1)
    before_origin = git(origin, "rev-parse", BRANCH)
    out = proposals(b, "drop-run", P_NAME).stdout
    assert P_NAME not in branch_files(b) and "push" in out
    assert git(origin, "rev-parse", BRANCH) == before_origin             # drop-run pushes nothing
    proposals(b, "push")
    assert covering(origin, D) == [Q_NAME] and branchops.d30_stops(b) == []


def test_a_way_out_after_an_append(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "a person's record")
    origin_gets(a, S_NAME, S)
    proposals(b, "fetch")                                                # merges S and appends P's supersedes
    assert store.read_branch(b, BRANCH).runs[P_NAME]["supersedes"] == [{"run": S_NAME, "changes": [D]}]
    origin_gets(a, QE_NAME, QE)
    proposals(b, "push", rc=1)                                           # P against a person run on E
    proposals(b, "drop-run", P_NAME)
    files = branch_files(b)
    assert P_NAME not in files and f"proposals/{Y}.md" not in files and S_NAME in files
    proposals(b, "push")
    assert covering(origin, D) == [S_NAME] and covering(origin, E) == [QE_NAME]


def test_a_pushed_once_run_file_loses_only_itself(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "a person's record")
    proposals(b, "push")
    proposals(a, "fetch")
    commit_files(a, {P_NAME: None}, "someone deletes the run file on origin")
    git(a, "push", "-q", "origin", BRANCH)
    tip = git(b, "rev-parse", BRANCH)
    proposals(b, "drop-run", P_NAME)
    assert git(b, "rev-parse", f"{BRANCH}^") == tip
    changed = git(b, "diff-tree", "--no-commit-id", "--name-only", "-r", BRANCH).splitlines()
    assert changed == [P_NAME]
    proposals(b, "push")
    files = branch_files(origin)
    assert P_NAME not in files and f"proposals/{Y}.md" in files


def test_a_stop_has_a_way_out_when_origin_s_branch_is_deleted(pair) -> None:
    # push's "absent" path still runs D30 against the stale tracking ref and names drop-run, so drop-run must run
    # without fetching: origin's tip holds nothing, and push then recreates the branch (AC59, C4).
    origin, a, b = pair
    origin_gets(a, Q_NAME, Q)
    proposals(b, "fetch")
    commit_files(b, {P_NAME: P}, "a person's record")
    git(origin, "branch", "-D", BRANCH)
    assert "drop-run" in proposals(b, "push", rc=1).stderr
    proposals(b, "drop-run", P_NAME)
    assert P_NAME not in branch_files(b)
    proposals(b, "push")
    assert git(origin, "rev-parse", BRANCH) == git(b, "rev-parse", BRANCH)


def test_a_run_file_on_origin_is_refused(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    proposals(b, "push")
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "drop-run", P_NAME, rc=2)
    assert "origin" in result.stderr and git(b, "rev-parse", BRANCH) == before


def test_a_run_file_the_branch_lacks_is_refused(pair) -> None:
    _, _, b = pair
    assert "no run file" in proposals(b, "drop-run", P_NAME, rc=2).stderr


def test_a_revert_that_cant_be_made_names_the_paths(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "a person's record")
    commit_files(b, {f"proposals/{Y}.md": proposal_text(meta(id=Y, state="deferred"))}, "decide Y deferred")
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "drop-run", P_NAME, rc=1)
    assert Y in result.stderr and ("decide" in result.stderr or "resolve" in result.stderr)
    assert git(b, "rev-parse", BRANCH) == before


def test_a_schedule_run_is_dropped_too(pair) -> None:
    origin, _, b = pair
    commit_files(b, {R_NAME: R}, "a schedule record, unpushed")
    before_origin = git(origin, "rev-parse", BRANCH)
    proposals(b, "drop-run", R_NAME)
    assert R_NAME not in branch_files(b)
    assert git(origin, "rev-parse", BRANCH) == before_origin             # drop-run pushes nothing
