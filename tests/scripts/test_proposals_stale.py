"""#132 D30: a run left unpushed by a failed push, in push and fetch (AC59)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, front, git, init_repo, meta, proposal_text,
                           proposals, with_origin)

import branchops  # noqa: E402
import store  # noqa: E402

D, E = "d" * 40, "e" * 40
X, Y = "20261212-aaaaaa", "20261212-bbbbbb"
G = "g-00000001"


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{X}.md": proposal_text(meta(id=X))}, "X")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def run_file(nonce: str, covered: list[str], ran_by: str | None = "schedule", **extra: object) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": c, "target": c, "blob": "f" * 40} for c in covered], **extra}
    if ran_by is not None:
        data["ran_by"] = ran_by
    return store.run_file_name(NOW, nonce), store.render_run(data)


R_NAME, R = run_file("1" * 16, [D, E])                       # b's stale schedule run
P_NAME, P = run_file("2" * 16, [D, E], ran_by="person")      # b's stale person run
S_NAME, S = run_file("3" * 16, [D], added=[Y, "../x"])        # origin's schedule run (ran_by schedule)
Q_NAME, Q = run_file("4" * 16, [D], ran_by="person")         # origin's person run


def origin_gets(a: Path, name: str, text: str, extra: dict | None = None) -> None:
    """Another clone's run reaches origin (a plain push, so a's own D30 check plays no part)."""
    commit_files(a, {name: text, **(extra or {})}, "origin's run")
    git(a, "push", "-q", "origin", BRANCH)


def covering(repo: Path, change: str) -> list[str]:
    runs = store.read_branch(repo, BRANCH).runs
    return sorted(n for n, entries in store.effective_covered(runs).items() if change in [e["change"] for e in entries])


@pytest.mark.parametrize("ran_by", ["schedule", None])
def test_a_stale_schedule_run_is_reverted_and_a_later_decide_stays(pair, ran_by) -> None:
    origin, a, b = pair
    name, text = run_file("1" * 16, [D, E], ran_by=ran_by)
    commit_files(b, {name: text, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "record (its push failed)")
    commit_files(b, {f"proposals/{X}.md": proposal_text(meta(id=X, state="deferred"))}, "decide X deferred")
    origin_gets(a, S_NAME, S)
    out = proposals(b, "push").stdout
    files = branch_files(origin)
    assert name not in files and f"proposals/{Y}.md" not in files
    assert front(files[f"proposals/{X}.md"])["state"] == "deferred"
    assert covering(origin, D) == [S_NAME] and covering(origin, E) == []
    assert "reverted" in out and name in out
    assert git(origin, "rev-parse", BRANCH) == git(b, "rev-parse", BRANCH)


def test_a_revert_that_meets_a_moved_proposal_stops(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "record")
    commit_files(b, {f"proposals/{Y}.md": proposal_text(meta(id=Y, state="deferred"))}, "decide Y deferred")
    origin_gets(a, S_NAME, S)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    assert Y in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def test_a_person_run_supersedes_a_schedule_run(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record (its push failed)")
    before = front(branch_files(b)[P_NAME])
    origin_gets(a, S_NAME, S)
    s_text = branch_files(origin)[S_NAME]
    out = proposals(b, "push").stdout
    files = branch_files(origin)
    after = front(files[P_NAME])
    assert after["supersedes"] == [{"run": S_NAME}]
    assert {k: v for k, v in after.items() if k != "supersedes"} == {k: v for k, v in before.items() if k != "supersedes"}
    assert files[S_NAME] == s_text                                      # no run file on origin changed
    tip = git(origin, "rev-parse", BRANCH)
    assert git(origin, "diff-tree", "--no-commit-id", "--name-only", "-r", tip).splitlines() == [P_NAME]
    assert covering(origin, D) == [P_NAME]
    assert Y in out and "../x" not in out                               # the superseded run's added ids, checked


def test_two_person_runs_stop(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    for word in (P_NAME, Q_NAME, D):
        assert word in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin
    assert any(P_NAME in line and Q_NAME in line for line in branchops.d30_stops(b))


def test_fetch_reverts_a_stale_schedule_run_locally(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R}, "record (its push failed)")
    origin_gets(a, S_NAME, S)
    before_origin = git(origin, "rev-parse", BRANCH)
    out = proposals(b, "fetch").stdout
    assert R_NAME not in branch_files(b) and "reverted" in out
    assert git(origin, "rev-parse", BRANCH) == before_origin             # fetch never pushes
    assert covering(b, D) == [S_NAME] and branchops.d30_stops(b) == []


def test_a_fetch_stop_changes_nothing_and_d30_stops_sees_it(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "fetch", rc=1)
    assert P_NAME in result.stderr and Q_NAME in result.stderr and git(b, "rev-parse", BRANCH) == before
    stops = branchops.d30_stops(b)
    assert stops and P_NAME in stops[0] and Q_NAME in stops[0] and D in stops[0]


def test_origins_files_survive_a_revert(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R, f"proposals/{Y}.md": proposal_text(meta(id=Y, owner="local-owner")),
                     f"groups/{G}/label": "local label", f"groups/{G}/0123456789ab-1": ""}, "record")
    origin_gets(a, S_NAME, S, {f"proposals/{Y}.md": proposal_text(meta(id=Y, owner="origin-owner")),
                               f"groups/{G}/label": "origin label", f"groups/{G}/0123456789ab-2": ""})
    proposals(b, "push")
    files = branch_files(origin)
    assert front(files[f"proposals/{Y}.md"])["owner"] == "origin-owner" and files[f"groups/{G}/label"] == "origin label"
    assert f"groups/{G}/0123456789ab-2" in files and f"groups/{G}/0123456789ab-1" not in files


def test_the_run_just_recorded_is_rolled_back_not_reverted(pair) -> None:
    origin, a, b = pair
    origin_gets(a, S_NAME, S)
    proposals(b, "fetch")
    before = git(b, "rev-parse", BRANCH)
    commit_files(b, {R_NAME: R}, "record")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=before)
    assert git(b, "rev-parse", BRANCH) == before                       # K5's rollback; no revert commit


def test_a_later_commit_under_the_runs_group_stops(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R, f"groups/{G}/label": "cache bugs", f"groups/{G}/0123456789ab-1": ""}, "record")
    commit_files(b, {f"groups/{G}/0123456789ab-2": ""}, "a later commit adds a text to the group")
    origin_gets(a, S_NAME, S)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    assert f"groups/{G}" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


@pytest.mark.parametrize("case", ["outside", "merge"])
def test_no_single_run_commit_stops(pair, case: str) -> None:
    origin, a, b = pair
    if case == "outside":
        commit_files(b, {R_NAME: R, "notes.txt": "x"}, "record, and a file outside the layout")
    else:
        tip, root = git(b, "rev-parse", BRANCH), git(b, "rev-list", "--max-parents=0", BRANCH)
        recorded = commit_files(b, {R_NAME: R}, "record")
        merge = git(b, "commit-tree", f"{recorded}^{{tree}}", "-p", tip, "-p", root, "-m", "a merge adds it")
        git(b, "update-ref", f"refs/heads/{BRANCH}", merge)
    origin_gets(a, S_NAME, S)
    assert "run commit can't be found" in proposals(b, "push", rc=1).stderr


@pytest.mark.parametrize("when", ["before", "after"])
def test_a_persons_move_survives_a_revert(pair, when: str) -> None:
    origin, a, b = pair
    entry = {"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "later",
             "items_at": 2}
    decided = meta(id=X, state="deferred", history=meta()["history"] + [entry])
    if when == "before":
        commit_files(b, {f"proposals/{X}.md": proposal_text(decided)}, "decide X deferred")
        back = dict(decided, state="proposed", items=["80", "93", "99"],
                    history=decided["history"] + [{"date": NOW, "from": "deferred", "to": "proposed", "by": "routine",
                                                   "reason": None, "items_at": 3}])
        commit_files(b, {R_NAME: R, f"proposals/{X}.md": proposal_text(back)}, "record: X back, with evidence")
    else:
        commit_files(b, {R_NAME: R, f"proposals/{X}.md": proposal_text(meta(id=X, items=["80", "93", "99"]))}, "record")
        commit_files(b, {f"proposals/{X}.md": proposal_text(dict(decided, items=["80", "93", "99"]))}, "decide X")
    origin_gets(a, S_NAME, S)
    proposals(b, "push")
    files = branch_files(origin)
    x = front(files[f"proposals/{X}.md"])
    assert x["state"] == "deferred" and x["items"] == ["80", "93"] and x["history"][-1] == entry
    assert "## deferred" in files["INDEX.md"] and X in files["INDEX.md"]


def test_a_pushed_person_run_stops(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    proposals(b, "push")                                                # pushed once
    proposals(a, "fetch")
    commit_files(a, {P_NAME: None}, "someone deletes it on origin")
    origin_gets(a, S_NAME, S)
    commit_files(b, {f"proposals/{X}.md": proposal_text(meta(id=X, state="deferred"))}, "an unrelated local move")
    before_origin = git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    for word in (P_NAME, S_NAME, D):
        assert word in result.stderr
    assert git(origin, "rev-parse", BRANCH) == before_origin


def test_a_stop_leaves_every_stale_run_unchanged(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R}, "a schedule record, which could be reverted")
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    before = git(b, "rev-parse", BRANCH)
    proposals(b, "push", rc=1)
    assert git(b, "rev-parse", BRANCH) == before and R_NAME in branch_files(b)


def test_stale_runs_leave_out_the_run_just_recorded(pair) -> None:
    origin, a, b = pair
    origin_gets(a, S_NAME, S)
    branchops.fetch_ref(b)
    tip = commit_files(b, {R_NAME: R}, "record")
    assert branchops.stale_runs(b, tip, branchops.ORIGIN_REF, recorded=frozenset({R_NAME})) == []
    assert branchops.stale_runs(b, tip, branchops.ORIGIN_REF) == [R_NAME]


def test_a_d30_ref_move_never_overwrites_a_concurrent_write(pair, monkeypatch) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R}, "record")
    origin_gets(a, S_NAME, S)
    real, state = branchops.git_argv, {}

    def spy(r, *args, **kw):
        if not state and str(r) == str(b) and args[:1] == ("update-ref",) and branchops.REF in args:
            cur = git(b, "rev-parse", BRANCH)
            new = git(b, "commit-tree", git(b, "rev-parse", f"{cur}^{{tree}}"), "-p", cur, "-m", "decide")
            git(b, "update-ref", branchops.REF, new)
            state["moved"] = new
        return real(r, *args, **kw)
    monkeypatch.setattr(branchops, "git_argv", spy)
    with pytest.raises(branchops.BranchError):
        branchops.fetch(b)
    assert git(b, "rev-parse", BRANCH) == state["moved"]


def test_fetch_appends_a_person_runs_supersedes_locally(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record (its push failed)")
    origin_gets(a, S_NAME, S)
    before_origin = git(origin, "rev-parse", BRANCH)
    out = proposals(b, "fetch").stdout
    assert front(branch_files(b)[P_NAME])["supersedes"] == [{"run": S_NAME}]
    assert covering(b, D) == [P_NAME] and branchops.d30_stops(b) == []
    assert git(origin, "rev-parse", BRANCH) == before_origin and Y in out and "../x" not in out


def test_fetch_stops_on_a_pushed_person_run_before_the_merge_deletes_it(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    proposals(b, "push")                                                # pushed once
    proposals(a, "fetch")
    commit_files(a, {P_NAME: None}, "someone deletes it on origin")
    origin_gets(a, S_NAME, S)
    commit_files(b, {f"proposals/{X}.md": proposal_text(meta(id=X, state="deferred"))}, "an unrelated local move")
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "fetch", rc=1)
    for word in (P_NAME, S_NAME, D):
        assert word in result.stderr
    assert git(b, "rev-parse", BRANCH) == before


def test_fetch_ahead_of_origin_reverts_a_stale_schedule_run(pair) -> None:
    origin, a, b = pair
    origin_gets(a, S_NAME, S)
    proposals(b, "fetch")                                               # b holds origin's tip
    commit_files(b, {R_NAME: R}, "record (its push failed in transport)")
    out = proposals(b, "fetch").stdout
    assert R_NAME not in branch_files(b) and "reverted" in out and "ahead" in out
    assert covering(b, D) == [S_NAME] and branchops.d30_stops(b) == []


def test_a_pushed_then_deleted_schedule_run_stops_and_names_drop_run(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R}, "a schedule record")
    proposals(b, "push")                                                # pushed once
    proposals(a, "fetch")
    commit_files(a, {R_NAME: None}, "someone deletes it on origin")
    origin_gets(a, S_NAME, S)
    commit_files(b, {f"proposals/{X}.md": proposal_text(meta(id=X, state="deferred"))}, "an unrelated local move")
    before_origin = git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    assert "pushed once" in result.stderr and f"drop-run {R_NAME}" in result.stderr and S_NAME in result.stderr
    assert git(origin, "rev-parse", BRANCH) == before_origin


def test_a_supersedes_append_that_fails_the_read_check_is_refused(pair) -> None:
    origin, a, b = pair                                  # D32: a missing named run is ignored, a person run is not
    tip = commit_files(b, {P_NAME: P, Q_NAME: Q}, "a person's record beside another person's")
    with pytest.raises(branchops.BranchError, match="fails the read check"):
        branchops._append_supersedes(b, tip, P_NAME, {Q_NAME: [D]})
    assert git(b, "rev-parse", BRANCH) == tip
