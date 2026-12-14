"""#132 D32: a run record split into part files, read all or nothing; `supersedes` names a run (AC61)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, front, git, init_repo, proposals,
                           with_origin)

import store  # noqa: E402

A, B, C, D = "a" * 40, "b" * 40, "c" * 40, "d" * 40


def entry(change: str) -> dict:
    return {"change": change, "target": change, "blob": "f" * 40}


def run(nonce: str, covered: list[str], parts: list[list[str]] = (), **fields: object) -> dict[str, str]:
    """A run file and its part files, as `record` would write them: with parts, the run file's covered is empty."""
    name = store.run_file_name(NOW, nonce)
    data = {"version": 1, "nonce": nonce, "date": NOW, "covered": [entry(c) for c in covered], **fields}
    if parts:
        data["parts"] = len(parts)
    out = {name: store.render_run(data)}
    for n, changes in enumerate(parts, 1):
        out[part_name(name, n)] = store.render_part({"version": 1, "run": name, "part": n,
                                                     "covered": [entry(c) for c in changes]})
    return out


def part_name(name: str, n: int) -> str:
    return name.removesuffix(".md") + f".part-{n}.md"


S = run("1" * 16, [], [[A], [B]], ran_by="schedule")          # a schedule run, all in parts
S_NAME = next(iter(S))
P = run("2" * 16, [A, C], ran_by="person", supersedes=[{"run": S_NAME}])
P_NAME = next(iter(P))
Q = run("3" * 16, [A], ran_by="person")
Q_NAME = next(iter(Q))


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    return r


def covered(repo: Path) -> dict[str, list[str]]:
    runs = store.read_branch(repo, BRANCH).runs
    return {n: sorted(e["change"] for e in es) for n, es in store.effective_covered(runs).items()}


def test_a_run_is_its_file_and_its_parts(repo: Path) -> None:
    commit_files(repo, S, "a split run")
    branch = store.read_branch(repo, BRANCH)
    assert branch.problems == [] and covered(repo) == {S_NAME: [A, B]}


def test_no_parts_field_reads_as_zero(repo: Path) -> None:
    commit_files(repo, Q, "a whole run")
    parsed, problem = store.parse_run(Q_NAME, Q[Q_NAME].encode())
    assert problem is None and parsed.get("parts", 0) == 0 and covered(repo) == {Q_NAME: [A]}


@pytest.mark.parametrize("case", ["missing", "malformed", "over-20-kb", "other-run", "past-parts"])
def test_a_run_with_a_bad_part_is_skipped_whole(repo: Path, case: str) -> None:
    files = dict(S)
    second = part_name(S_NAME, 2)
    if case == "missing":
        files.pop(second)
    elif case == "malformed":
        files[second] = "---\nnot json\n---\n"
    elif case == "over-20-kb":
        files[second] = store.render_part({"version": 1, "run": S_NAME, "part": 2,
                                           "covered": [entry(f"{i:040x}") for i in range(200)]})
    elif case == "other-run":
        files[second] = files[second].replace(S_NAME, Q_NAME)
        files.update(Q)
    else:
        files[part_name(S_NAME, 3)] = store.render_part({"version": 1, "run": S_NAME, "part": 3, "covered": [entry(C)]})
    commit_files(repo, files, case)
    branch = store.read_branch(repo, BRANCH)
    assert S_NAME not in branch.runs
    assert any(S_NAME.removesuffix(".md") in p for p in branch.problems)


def test_a_part_with_no_run_file_is_reported_and_covers_nothing(repo: Path) -> None:
    commit_files(repo, {part_name(S_NAME, 1): S[part_name(S_NAME, 1)]}, "an orphan part")
    branch = store.read_branch(repo, BRANCH)
    assert branch.runs == {} and any("part-1" in p for p in branch.problems)


@pytest.mark.parametrize("name", [S_NAME.removesuffix(".md") + f".{bad}.md"
                                  for bad in ("part-0", "part-01", "part-100", "part-x")]
                         + ["runs/x-retro-of-retros.part-1.md"])          # a stem matching no run pattern
def test_a_bad_part_name_is_reported_and_covers_nothing(repo: Path, name: str, monkeypatch) -> None:
    commit_files(repo, {**Q, name: S[part_name(S_NAME, 1)]}, "good part bytes under a bad name")
    blob = git(repo, "rev-parse", f"{BRANCH}:{name}")
    read: list[tuple] = []
    real = store._git_bytes
    monkeypatch.setattr(store, "_git_bytes", lambda root, *args: (read.append(args), real(root, *args))[1])
    branch = store.read_branch(repo, BRANCH)
    assert set(branch.runs) == {Q_NAME}
    assert any(store.safe(name) in p and "name" in p for p in branch.problems)
    assert ("cat-file", "blob", blob) not in read                       # the name is checked before any read


@pytest.mark.parametrize("change", [
    {"part": 2},                                                    # differs from its name's n
    {"extra": 1},                                                   # a key other than the four
    {"covered": [{"change": A, "target": A}]},                      # no blob
    {"covered": [{**entry(A), "note": "x"}]},                       # an extra entry key
    {"covered": [{"change": A, "target": "a" * 12, "blob": "f" * 40}]},   # a short target
])
def test_a_part_s_fields_and_entries_are_checked(repo: Path, change: dict) -> None:
    first = part_name(S_NAME, 1)
    data = {"version": 1, "run": S_NAME, "part": 1, "covered": [entry(A)], **change}
    commit_files(repo, {**S, first: store.render_part(data)}, "a bad part")
    branch = store.read_branch(repo, BRANCH)
    assert S_NAME not in branch.runs
    assert any(p.startswith(first + ": ") for p in branch.problems)


@pytest.mark.parametrize("covered, parts", [([], [[A], [A]]), ([A], [[A]]),   # part and part; run file and part
                                            ([A, A], [])])                    # a whole run file, no parts
def test_a_change_listed_twice_skips_the_run(repo: Path, covered: list, parts: list) -> None:
    files = run("4" * 16, covered, parts)
    commit_files(repo, files, "A twice")
    branch = store.read_branch(repo, BRANCH)
    assert branch.runs == {} and any(next(iter(files)).removesuffix(".md") in p for p in branch.problems)


def test_supersedes_names_a_run_and_the_overlap_counts_once(repo: Path) -> None:
    commit_files(repo, {**S, **P}, "a person run superseding a split schedule run")
    assert covered(repo) == {S_NAME: [B], P_NAME: [A, C]}


@pytest.mark.parametrize("entries", [
    [{"run": S_NAME, "changes": [A]}],          # D30's old form
    [{"run": S_NAME}, {"run": S_NAME}],         # one run twice
    [{"run": Q_NAME}],                          # a person run
    [{"run": "../x"}],
])
def test_bad_supersedes_entries_skip_the_run(repo: Path, entries: list) -> None:
    person = run("2" * 16, [A, C], ran_by="person", supersedes=entries)
    commit_files(repo, {**S, **Q, **person}, "bad supersedes")
    branch = store.read_branch(repo, BRANCH)
    assert P_NAME not in branch.runs and not any("../x" in p for p in branch.problems)


def test_supersedes_naming_a_run_that_shares_nothing_skips_the_run(repo: Path) -> None:
    other = run("5" * 16, [D], ran_by="schedule")
    person = run("2" * 16, [A, C], ran_by="person", supersedes=[{"run": next(iter(other))}])
    commit_files(repo, {**other, **person}, "nothing shared")
    assert P_NAME not in store.read_branch(repo, BRANCH).runs


@pytest.mark.parametrize("case", ["missing", "skipped"])
def test_a_missing_or_skipped_superseded_run_is_ignored(repo: Path, case: str) -> None:
    files = dict(P) if case == "missing" else {**S, **P, part_name(S_NAME, 2): None}
    commit_files(repo, {k: v for k, v in files.items() if v is not None}, case)
    branch = store.read_branch(repo, BRANCH)
    assert covered(repo) == {P_NAME: [A, C]}
    assert any(P_NAME in p and "supersedes" in p for p in branch.problems)
    assert not any(S_NAME in p for p in branch.problems if "supersedes" in p)


def test_a_schedule_run_cant_supersede(repo: Path) -> None:
    one = run("6" * 16, [A], ran_by="schedule")
    two = run("7" * 16, [A], ran_by="schedule", supersedes=[{"run": next(iter(one))}])
    one = run("6" * 16, [A], ran_by="schedule", supersedes=[{"run": next(iter(two))}])
    commit_files(repo, {**one, **two}, "two schedule runs naming each other")
    branch = store.read_branch(repo, BRANCH)
    assert branch.runs == {} and len([p for p in branch.problems if "supersedes" in p]) == 2


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def test_a_stale_schedule_run_overlapping_through_a_part_is_reverted(pair) -> None:
    origin, a, b = pair
    mine = run("8" * 16, [B], ran_by="schedule")
    commit_files(b, mine, "a schedule record (its push failed)")
    commit_files(a, run("9" * 16, [], [[A], [C], [B]], ran_by="schedule"), "origin's split run")
    git(a, "push", "-q", "origin", BRANCH)
    out = proposals(b, "push").stdout
    assert "reverted" in out and next(iter(mine)) not in branch_files(origin)


def test_an_append_adds_a_run_once(pair) -> None:
    origin, a, b = pair
    commit_files(b, P | {P_NAME: run("2" * 16, [A, C], ran_by="person")[P_NAME]}, "a person record")
    commit_files(a, S, "origin's schedule run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push")
    assert front(branch_files(origin)[P_NAME])["supersedes"] == [{"run": S_NAME}]
    import branchops
    head = git(b, "rev-parse", BRANCH)                           # b's tree now holds S and P with [{run: S}]
    assert branchops._append_supersedes(b, head, P_NAME, {S_NAME: [A]}) == head    # nothing new: no commit


def test_an_append_over_20_kb_stops_the_push(pair) -> None:
    origin, a, b = pair
    full = [{"run": store.run_file_name(NOW, f"{i:016x}")} for i in range(1000, 1000 + 281)]
    person = run("2" * 16, [A, C], ran_by="person")
    data = front(person[P_NAME]) | {"supersedes": full}
    text = store.render_run(data)
    assert len(text.encode()) <= store.MAX_BYTES < len(text.encode()) + 80
    commit_files(b, {P_NAME: text}, "a person record near 20 KB")
    commit_files(a, S, "origin's schedule run")
    git(a, "push", "-q", "origin", BRANCH)
    before = git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    assert P_NAME in result.stderr and "20 KB" in result.stderr and "drop-run" in result.stderr
    assert git(origin, "rev-parse", BRANCH) == before
