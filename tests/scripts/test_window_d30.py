"""#132 D30 in window.py select: ran_by, supersedes and the stop (AC59)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, WINDOW, clone, commit_files, git, init_repo, proposals, run_script, with_origin

import store  # noqa: E402


def note(repo: Path, target: str, items: list[str]) -> None:
    block = {"version": 1, "change": target, "items": items, "runs": 1, "friction": {}, "classes": {},
             "missed": [], "lens_gaps": []}
    text = (f"<!-- resistance-engine:retrospective change={target} -->\n# R\n\n"
            f"<!-- resistance-engine:retrospective-summary\n{json.dumps(block)}\n-->\n")
    git(repo, "notes", "--ref", "retrospectives", "add", "-f", "-m", text, target)


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, list[str]]:
    r = init_repo(tmp_path / "r")
    revs = []
    for i in range(5):
        (r / "app.py").write_text(f"x = {i}\n")
        git(r, "commit", "-qam", f"c{i + 1}")
        revs.append(git(r, "rev-parse", "HEAD"))
        note(r, revs[-1], [f"item{i + 1}"])
    proposals(r, "fetch")
    return r, revs


def blobs(repo: Path) -> dict[str, str]:
    rows = git(repo, "notes", "--ref", "retrospectives", "list").splitlines()
    return {target: blob for blob, target in (row.split() for row in rows)}


def run_record(nonce: str, date: str, targets: list[str], b: dict, **fields: object) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": date,
            "covered": [{"change": t, "target": t, "blob": b[t]} for t in targets], **fields}
    return store.run_file_name(date, nonce), store.render_run(data)


def state_base(repo: Path) -> Path:
    return Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "retro-of-retros"


@pytest.mark.parametrize("flag, ran_by", [(["--scheduled"], "schedule"), ([], "person")])
def test_scheduled_is_stored_in_run_json(repo, flag: list[str], ran_by: str) -> None:
    r, _ = repo
    out = json.loads(run_script(WINDOW, r, "select", *flag).stdout)
    state = state_base(r) / out["nonce"]
    assert json.loads((state / "run.json").read_text())["ran_by"] == ran_by
    window = json.loads((state / "window.json").read_text())
    import recordplan
    assert "ran_by" not in window and recordplan.check_window(window) == []


def test_a_superseded_change_counts_once_for_the_person_run(repo) -> None:
    r, revs = repo
    b = blobs(r)
    s_name, s = run_record("1" * 16, "2026-12-05T00:00:00Z", revs[:2], b, ran_by="schedule")
    p_name, p = run_record("2" * 16, "2026-12-01T00:00:00Z", revs[1:3], b, ran_by="person",
                           supersedes=[{"run": s_name}])                 # D32: the overlap is computed
    commit_files(r, {s_name: s, p_name: p}, "a schedule run and the person run that supersedes it")
    out = json.loads(run_script(WINDOW, r, "select").stdout)
    assert out["window"] == revs[3:]
    assert out["previous"] == revs[:1]                          # S is the newest run; revs[1] is P's now
    assert out["counted"] == {"window": 2, "previous": 1}
    import candidates
    covered = candidates.covered(store.read_branch(r, f"refs/heads/{BRANCH}"))
    assert covered[revs[1]]["run"] == p_name and covered[revs[0]]["run"] == s_name


def test_without_supersedes_the_previous_window_is_whole(repo) -> None:
    r, revs = repo
    s_name, s = run_record("1" * 16, "2026-12-05T00:00:00Z", revs[:2], blobs(r), ran_by="schedule")
    commit_files(r, {s_name: s}, "one run")
    out = json.loads(run_script(WINDOW, r, "select").stdout)
    assert out["previous"] == revs[:2] and out["counted"]["previous"] == 2


def test_a_supersedes_naming_a_missing_run_is_ignored_and_reported(repo) -> None:
    # D32: a {run} entry naming a missing or skipped run is reported and ignored; the person run keeps its set.
    r, revs = repo
    missing = "runs/20261201T000000Z-abcdef-retro-of-retros.md"           # no such run file on the branch
    p_name, p = run_record("2" * 16, "2026-12-02T00:00:00Z", revs[1:3], blobs(r), ran_by="person",
                           supersedes=[{"run": missing}])
    commit_files(r, {p_name: p}, "a person's run naming a run file that doesn't exist")
    out = json.loads(run_script(WINDOW, r, "select").stdout)
    assert out["window"] == [revs[0], *revs[3:]]                           # the person run still covers its own
    assert any(p_name in problem and "supersedes" in problem for problem in out["problems"])
    assert missing not in json.dumps(out)


def test_a_skipped_run_s_supersedes_takes_nothing(repo) -> None:
    # A person run naming a person run is skipped whole (D32), so its {run: S} entry must not take revs[1] from S.
    r, revs = repo
    b = blobs(r)
    s_name, s = run_record("1" * 16, "2026-12-05T00:00:00Z", revs[:2], b, ran_by="schedule")
    q_name, q = run_record("3" * 16, "2026-12-03T00:00:00Z", revs[4:5], b, ran_by="person")
    p_name, p = run_record("2" * 16, "2026-12-02T00:00:00Z", revs[1:3], b, ran_by="person",
                           supersedes=[{"run": s_name}, {"run": q_name}])
    commit_files(r, {s_name: s, q_name: q, p_name: p}, "a skipped person run superseding S")
    out = json.loads(run_script(WINDOW, r, "select").stdout)
    import candidates
    covered = candidates.covered(store.read_branch(r, f"refs/heads/{BRANCH}"))
    assert covered[revs[1]]["run"] == s_name and revs[2] in out["window"]
    assert out["window"] == [revs[2], revs[3]] and out["previous"] == revs[:2]
    assert any(p_name in problem for problem in out["problems"])


def shared(repo, tmp_path: Path) -> Path:
    """An origin for r, and a second clone that writes to it."""
    r, _ = repo
    origin = with_origin(r, tmp_path)
    git(r, "push", "-q", "origin", BRANCH)
    other = clone(origin, tmp_path / "other")
    proposals(other, "fetch")
    return other


def test_select_refuses_after_an_unresolved_d30_stop(repo, tmp_path: Path) -> None:
    r, revs = repo
    b = blobs(r)
    other = shared(repo, tmp_path)
    q_name, q = run_record("4" * 16, "2026-12-06T00:00:00Z", revs[:1], b, ran_by="person")
    commit_files(other, {q_name: q}, "another person's run")
    git(other, "push", "-q", "origin", BRANCH)
    p_name, p = run_record("2" * 16, "2026-12-07T00:00:00Z", revs[:1], b, ran_by="person")
    commit_files(r, {p_name: p}, "this clone's person run; its push failed")
    proposals(r, "fetch", rc=1)
    base = state_base(r)
    exclude = base.parent / "info" / "exclude"
    before = exclude.read_bytes() if exclude.exists() else None
    result = run_script(WINDOW, r, "select", rc=2)
    assert p_name in result.stderr and q_name in result.stderr and "drop-run" in result.stderr
    # P2-A17: refused before runfolders.create (which also runs the old-run cleanup), so no base folder or exclude line.
    assert not base.exists() and not (r / ".retro-of-retros").exists()
    assert (exclude.read_bytes() if exclude.exists() else None) == before


def test_after_fetch_reverts_a_stale_run_select_counts_once(repo, tmp_path: Path) -> None:
    r, revs = repo
    b = blobs(r)
    other = shared(repo, tmp_path)
    s_name, s = run_record("1" * 16, "2026-12-06T00:00:00Z", revs[:1], b, ran_by="schedule")
    commit_files(other, {s_name: s}, "another clone's run")
    git(other, "push", "-q", "origin", BRANCH)
    r_name, r_text = run_record("3" * 16, "2026-12-07T00:00:00Z", revs[:2], b, ran_by="schedule")
    commit_files(r, {r_name: r_text}, "this clone's scheduled run; its push failed")
    proposals(r, "fetch")
    out = json.loads(run_script(WINDOW, r, "select").stdout)
    assert revs[0] not in out["window"] and revs[1] in out["window"]   # revs[0] once, for S; R's revs[1] is free


def test_a_fully_superseded_newest_run_leaves_no_previous_window(repo) -> None:
    # D30 + D32: the newest run read whole is S; every change it covered is P's now, so the previous window is
    # S's effective set, which is empty, and there is no fallback to an older run (only a skipped run falls back).
    r, revs = repo
    b = blobs(r)
    s_name, s = run_record("1" * 16, "2026-12-05T00:00:00Z", revs[:2], b, ran_by="schedule")
    p_name, p = run_record("2" * 16, "2026-12-01T00:00:00Z", revs[:3], b, ran_by="person",
                           supersedes=[{"run": s_name}])
    commit_files(r, {s_name: s, p_name: p}, "S wholly superseded by P")
    out = json.loads(run_script(WINDOW, r, "select").stdout)
    assert out["window"] == revs[3:] and out["problems"] == []
    assert out["previous"] == [] and out["counted"] == {"window": 2, "previous": 0} and out["trends"] == {}


def test_a_failed_ran_by_write_removes_the_runs_folders(repo, monkeypatch, capsys) -> None:
    import runfolders
    import window
    r, _ = repo
    monkeypatch.chdir(r)

    real = runfolders.save_state

    def boom(run, data):
        if "ran_by" in data:
            raise OSError("disk full")
        real(run, data)

    monkeypatch.setattr(runfolders, "save_state", boom)
    assert window.main(["select"]) == 2
    assert "OSError" in capsys.readouterr().err
    base = state_base(r)
    replies = r / ".retro-of-retros" / "replies"
    assert [p for d in (base, replies) if d.exists() for p in d.iterdir()] == []


def test_counted_window_is_this_window_with_a_changed_note(repo) -> None:
    # A changed note is reported, never counted again: it adds nothing to either denominator.
    r, revs = repo
    s_name, s = run_record("1" * 16, "2026-12-05T00:00:00Z", revs[:2], blobs(r), ran_by="schedule")
    commit_files(r, {s_name: s}, "one run")
    note(r, revs[0], ["item1", "edited"])
    out = json.loads(run_script(WINDOW, r, "select").stdout)
    assert out["changed_notes"] == [revs[0]] and out["window"] == revs[2:]
    assert out["counted"] == {"window": 3, "previous": 2}
