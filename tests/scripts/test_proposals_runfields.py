"""#132 D30's run-file fields (ran_by, supersedes) on every read, and K2's count names (AC59 Fields, Paths first)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, NOW, commit_files, init_repo, meta, proposal_text, proposals

import checks  # noqa: E402
import store  # noqa: E402

A, B, C = "a" * 40, "b" * 40, "c" * 40


def run(nonce: str, covered: list[str], **fields: object) -> tuple[str, dict]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": x, "target": x, "blob": "d" * 40} for x in covered], **fields}
    return store.run_file_name(NOW, nonce), data


def parse(name: str, data: dict):
    return store.parse_run(name, store.render_run(data).encode())


S_NAME, S = run("1" * 16, [A, B], ran_by="schedule")
P_NAME, P = run("2" * 16, [A, C], ran_by="person", supersedes=[{"run": S_NAME, "changes": [A]}])
Q_NAME, Q = run("3" * 16, [A], ran_by="person")


@pytest.mark.parametrize("value, ok", [("schedule", True), ("person", True), ("robot", False), ("", False),
                                       (None, False), (1, False)])
def test_ran_by_is_schedule_or_person(value: object, ok: bool) -> None:
    parsed, problem = parse(S_NAME, {**S, "ran_by": value})
    assert (parsed is not None) is ok
    if not ok:
        assert "ran_by" in problem


def test_a_run_file_without_ran_by_reads_as_schedule() -> None:
    parsed, problem = parse(S_NAME, {k: v for k, v in S.items() if k != "ran_by"})
    assert problem is None and store.ran_by(parsed) == "schedule" and store.supersedes(parsed) == []


@pytest.mark.parametrize("entries", [
    "all",
    [{"run": "../x", "changes": [A]}],
    [{"run": "runs/x.md", "changes": [A]}],
    [{"run": S_NAME, "changes": ["abc"]}],
    [{"run": S_NAME, "changes": [B]}],                 # B is not in P's own covered
    [{"run": S_NAME, "changes": []}],
    [{"run": S_NAME, "changes": [A], "extra": 1}],
    [{"run": P_NAME, "changes": [A]}],                 # its own name
])
def test_supersedes_entries_are_checked_in_their_own_file(entries: object) -> None:
    parsed, problem = parse(P_NAME, {**P, "supersedes": entries})
    assert parsed is None and "supersedes" in problem and "../x" not in problem


def test_a_schedule_run_never_supersedes() -> None:
    parsed, problem = parse(S_NAME, {**S, "supersedes": [{"run": Q_NAME, "changes": [A]}]})
    assert parsed is None and "supersedes" in problem


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    return r


def files(*runs: tuple[str, dict]) -> dict[str, str]:
    return {name: store.render_run(data) for name, data in runs}


def test_a_person_run_superseding_a_schedule_run_reads_and_counts_once(repo: Path) -> None:
    commit_files(repo, files((S_NAME, S), (P_NAME, P)), "two runs")
    branch = store.read_branch(repo, BRANCH)
    assert set(branch.runs) == {S_NAME, P_NAME} and branch.problems == []
    covered = {name: [e["change"] for e in entries] for name, entries in store.effective_covered(branch.runs).items()}
    assert covered == {S_NAME: [B], P_NAME: [A, C]}


@pytest.mark.parametrize("case", ["missing", "person", "not-covered"])
def test_supersedes_naming_a_missing_or_person_run_is_skipped(repo: Path, case: str) -> None:
    if case == "missing":
        runs = files((P_NAME, P))
    elif case == "person":
        runs = files((Q_NAME, Q), (P_NAME, {**P, "supersedes": [{"run": Q_NAME, "changes": [A]}]}))
    else:
        runs = files((S_NAME, run("1" * 16, [B], ran_by="schedule")[1]), (P_NAME, P))   # S without A
    commit_files(repo, runs, case)
    branch = store.read_branch(repo, BRANCH)
    assert P_NAME not in branch.runs
    assert any(P_NAME in p and "supersedes" in p for p in branch.problems)


@pytest.mark.parametrize("counts, ok", [({"items": 2, "changes": 3, "texts": 1, "groups": 1}, True),
                                        ({"items": 2, "repos": 1}, False), ({"acme": 1}, False)])
def test_feedback_counts_name_only_items_changes_texts_groups(counts: dict, ok: bool) -> None:
    fb = {"lens": "data-integrity", "kind": "lens-gap", "counts": counts, "labels": ["item-1"]}
    draft = {"kind": "skill-feedback", "target": "skills/a/SKILL.md", "owner": "maintainer",
             "evidence": {"items": [], "changes": [], "texts": [], "groups": []}, "body": "", "diff": "",
             "rule": None, "links": [], "feedback": fb}
    assert (checks.draft_problems(draft, inputs=[], tree=set(), commits=set()) == []) is ok
    parsed, _problem = store.parse_proposal("proposals/20261212-abcdef.md",
                                            proposal_text(meta(kind="skill-feedback", rule=None, feedback=fb)).encode())
    assert (parsed is not None) is ok
