"""#132 D32: record writes a split run record in one commit; D30's revert and drop-run take it whole (AC61)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
import json

from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, front, git, init_repo, meta, proposal_text,
                           proposals, with_origin)
from test_proposals_record import ready  # noqa: F401  (fixture: a checkout and a judged run)

import branchops  # noqa: E402
import store  # noqa: E402


def entries(count: int, start: int = 0) -> list[dict]:
    return [{"change": f"{i:040x}", "target": f"{i:040x}", "blob": "f" * 40} for i in range(start, start + count)]


def runs_of(repo: Path) -> dict[str, str]:
    return {n: t for n, t in branch_files(repo).items() if n.startswith("runs/")}


def recorded(ready, *, covered: list[dict], rc: int = 0, **fields: object):
    repo, run = ready
    w = json.loads((run.state / "window.json").read_text())
    w["covered"] = covered
    w.update(fields)
    (run.state / "window.json").write_text(json.dumps(w))
    return proposals(repo, "record", "--run", run.nonce, rc=rc)


def test_250_changes_are_covered_in_one_commit(ready) -> None:
    repo = ready[0]
    before = git(repo, "rev-parse", BRANCH)
    recorded(ready, covered=entries(250))
    files = runs_of(repo)
    run_name = next(n for n in files if store.RUN_FILE.fullmatch(n))
    run = front(files[run_name])
    assert run["covered"] == [] and run["parts"] == len(files) - 1 >= 3
    assert all(len(t.encode()) <= store.MAX_BYTES for t in files.values())
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"
    got = store.read_branch(repo, BRANCH).runs[run_name]["covered"]
    assert sorted(e["change"] for e in got) == sorted(e["change"] for e in entries(250))


def test_a_run_file_keeps_a_4_kb_reserve(ready) -> None:
    repo = ready[0]
    count = 90
    bare = store.render_run({"version": 1, "nonce": "0" * 16, "date": NOW, "covered": entries(count)})
    assert store.RUN_KEEP < len(bare.encode()) <= store.MAX_BYTES - 2000   # whole, it would fit 20 KB but not 16 KB
    recorded(ready, covered=entries(count))
    files = runs_of(repo)
    run_name = next(n for n in files if store.RUN_FILE.fullmatch(n))
    run = front(files[run_name])
    assert run["parts"] >= 1 and run["covered"] == []


def test_split_covered_keeps_every_entry_in_order() -> None:
    data = {"version": 1, "nonce": "0" * 16, "date": NOW, "ran_by": "schedule", "covered": []}
    small_run, small_parts = store.split_covered(data, entries(3))
    assert front(small_run)["covered"] == entries(3) and "parts" not in front(small_run) and small_parts == []
    run_text, part_texts = store.split_covered(data, entries(250))
    run = front(run_text)
    name = store.run_file_name(NOW, "0" * 16)
    assert run["covered"] == [] and run["parts"] == len(part_texts) >= 3
    parsed = [store.parse_part(store.part_file_name(name, n), t.encode())[0] for n, t in enumerate(part_texts, 1)]
    assert [e for p in parsed for e in p["covered"]] == entries(250)
    assert all(len(t.encode()) <= store.MAX_BYTES for t in part_texts)
    assert len(store.render_part({**parsed[0], "covered": parsed[0]["covered"] + entries(1, 999)}).encode()) \
        > store.MAX_BYTES                                       # each part but the last is filled
    with pytest.raises(ValueError, match="more than 99"):
        store.split_covered(data, entries(99 * 120))


def test_more_than_99_parts_refuses_and_writes_nothing(ready) -> None:
    repo = ready[0]
    before = git(repo, "rev-parse", BRANCH)
    result = recorded(ready, covered=entries(99 * 120), rc=2)
    assert "99" in result.stderr and git(repo, "rev-parse", BRANCH) == before


def test_other_fields_still_capped(ready) -> None:
    repo = ready[0]
    before = git(repo, "rev-parse", BRANCH)
    result = recorded(ready, covered=entries(3), unsent=[f"0123456789ab:{n}" for n in range(1, 1501)], rc=2)
    assert "20 KB" in result.stderr and git(repo, "rev-parse", BRANCH) == before


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def split(nonce: str, parts: list[list[dict]], ran_by: str = "schedule") -> dict[str, str]:
    name = store.run_file_name(NOW, nonce)
    out = {name: store.render_run({"version": 1, "nonce": nonce, "date": NOW, "ran_by": ran_by, "covered": [],
                                   "parts": len(parts)})}
    for n, covered in enumerate(parts, 1):
        out[store.part_file_name(name, n)] = store.render_part({"version": 1, "run": name, "part": n,
                                                                "covered": covered})
    return out


def test_a_stale_split_run_is_reverted_with_its_parts(pair) -> None:
    origin, a, b = pair
    mine = split("1" * 16, [entries(1), entries(1, 1)])
    commit_files(b, mine, "a split schedule record (its push failed)")
    commit_files(a, split("2" * 16, [entries(1, 1)]), "origin's run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push")
    assert not set(mine) & set(branch_files(origin))


def test_a_later_edit_to_the_run_s_own_part_does_not_stop_its_revert(pair) -> None:
    # later_changes doesn't watch the run's own part files: the revert removes them whole (D32, P2-A22).
    origin, a, b = pair
    mine = split("1" * 16, [entries(1), entries(1, 1)])
    commit_files(b, mine, "a split schedule record (its push failed)")
    name = next(iter(mine))
    second = store.part_file_name(name, 2)
    commit_files(b, {second: store.render_part({"version": 1, "run": name, "part": 2,
                                                "covered": [{**entries(1, 1)[0], "blob": "e" * 40}]})},
                 "a later local edit to the run's own part")
    commit_files(a, split("2" * 16, [entries(1, 1)]), "origin's run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push")
    assert not set(mine) & set(branch_files(b)) and not set(mine) & set(branch_files(origin))


@pytest.mark.parametrize("case", ["uncounted", "another-run"])
def test_a_record_commit_with_an_uncounted_part_is_not_found(pair, case: str) -> None:
    origin, a, b = pair
    mine = split("1" * 16, [entries(1)])
    name = next(iter(mine))
    owner, n = (name, 2) if case == "uncounted" else (store.run_file_name(NOW, "9" * 16), 1)
    mine[store.part_file_name(owner, n)] = store.render_part({"version": 1, "run": owner, "part": n,
                                                              "covered": entries(1, 5)})
    commit_files(b, mine, f"a record commit with {case} part")
    with pytest.raises(branchops.BranchError) as caught:
        branchops.run_commit(b, git(b, "rev-parse", BRANCH), name, None)
    assert "parts field doesn't count" in caught.value.message
    before = git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)                          # the shape stops the push, overlap or not
    assert name in result.stderr and "can't be found" in result.stderr
    assert git(origin, "rev-parse", BRANCH) == before


def test_drop_run_removes_a_once_held_run_and_its_parts(pair) -> None:
    origin, a, b = pair
    mine = split("1" * 16, [entries(1), entries(1, 1)], ran_by="person")
    commit_files(b, mine, "a person record")
    proposals(b, "push")
    proposals(a, "fetch")
    commit_files(a, {n: None for n in mine}, "someone deletes the run and its parts on origin")
    git(a, "push", "-q", "origin", BRANCH)
    tip = git(b, "rev-parse", BRANCH)                            # no fetch: b still holds them
    proposals(b, "drop-run", next(iter(mine)))
    assert git(b, "rev-parse", f"{BRANCH}^") == tip
    changed = git(b, "diff-tree", "--no-commit-id", "--name-only", "-r", BRANCH).splitlines()
    assert changed == sorted(mine)                               # the run file and both parts, nothing else


def test_a_deleted_origin_branch_is_recreated_with_a_merged_run(pair) -> None:
    # D31 "Recreate it" with D32's shape check: a run merged in from another clone must not stop the push.
    origin, a, b = pair
    theirs = split("5" * 16, [entries(1)])
    commit_files(a, theirs, "a's run")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"))}, "b's own move")
    proposals(b, "fetch")                                        # a merge brings a's run in
    git(origin, "branch", "-D", BRANCH)                          # origin's branch deleted
    git(b, "update-ref", "-d", f"refs/remotes/origin/{BRANCH}")  # and the tracking ref pruned
    proposals(b, "push")
    assert set(theirs) | {"proposals/20261212-bbbbbb.md"} <= set(branch_files(origin))


def test_a_whole_person_run_near_16_kb_takes_an_append(pair) -> None:
    # AC61 "A whole run keeps room", first half: the 4 KB reserve holds a supersedes append.
    origin, a, b = pair
    nonce = "3" * 16
    name = store.run_file_name(NOW, nonce)

    def text(n: int) -> str:
        return store.render_run({"version": 1, "nonce": nonce, "date": NOW, "ran_by": "person",
                                 "covered": entries(n)})
    n = max(k for k in range(1, 200) if len(text(k).encode()) <= store.RUN_KEEP)
    commit_files(b, {name: text(n)}, "a whole person record just under 16 KB (its push failed)")
    s = split("4" * 16, [entries(1)])                            # shares entries(1)[0] with it
    commit_files(a, s, "origin's schedule run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push")
    after = branch_files(origin)[name]
    assert front(after)["supersedes"] == [{"run": next(iter(s))}] and len(after.encode()) <= store.MAX_BYTES
