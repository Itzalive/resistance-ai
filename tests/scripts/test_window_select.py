"""#132 window.py select: the covered set and the two windows (AC7-AC10, K3, D5)."""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import pytest

from retro_support import ENV, NOW, WINDOW, commit_files, git, init_repo, proposals, run_script, with_origin

import store  # noqa: E402

A40 = "a" * 40


def note(repo: Path, target: str, *, items: list[str], good: bool = True, extra: str = "",
         change: str | None = None) -> None:
    change = change or target
    block = {"version": 1, "change": change, "items": items, "runs": 1, "friction": {}, "classes": {},
             "missed": [], "lens_gaps": []}
    if not good:
        block["items"] = ["bad <id>"]
    text = (f"<!-- resistance-engine:retrospective change={change} -->\n# R\n\n{extra}\n\n"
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
        note(r, revs[-1], items=[f"item{i + 1}"])
    proposals(r, "fetch")
    return r, revs


def run_record(nonce: str, date: str, targets: list[str], blobs: dict[str, str]) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": date,
            "covered": [{"change": t, "target": t, "blob": blobs[t]} for t in targets]}
    return store.run_file_name(date, nonce), store.render_run(data)


def blobs(repo: Path) -> dict[str, str]:
    rows = git(repo, "notes", "--ref", "retrospectives", "list").splitlines()
    return {target: blob for blob, target in (row.split() for row in rows)}


def select(repo: Path, rc: int = 0) -> dict:
    result = run_script(WINDOW, repo, "select", rc=rc)
    return json.loads(result.stdout) if rc == 0 else result


def test_this_window_is_what_no_run_record_covers(repo) -> None:
    r, revs = repo
    b = blobs(r)
    n1, t1 = run_record("1" * 16, "2026-12-01T00:00:00Z", revs[:2], b)
    commit_files(r, {n1: t1}, "run 1")
    n2, t2 = run_record("2" * 16, "2026-12-05T00:00:00Z", revs[2:3], b)
    commit_files(r, {n2: t2}, "run 2, unpushed")
    out = select(r)
    assert out["window"] == revs[3:] and out["previous"] == revs[2:3]
    assert len(out["nonce"]) == 16


def test_an_unpushed_run_record_covers_even_with_an_origin(repo, tmp_path: Path) -> None:
    # K3: the local branch holds pushed and unpushed run files; origin's copy alone would miss run 2 (C1 F2).
    r, revs = repo
    b = blobs(r)
    with_origin(r, tmp_path)
    n1, t1 = run_record("1" * 16, "2026-12-01T00:00:00Z", revs[:2], b)
    commit_files(r, {n1: t1}, "run 1")
    git(r, "push", "-q", "origin", "retrospective-proposals")
    n2, t2 = run_record("2" * 16, "2026-12-05T00:00:00Z", revs[2:3], b)
    commit_files(r, {n2: t2}, "run 2, unpushed")
    out = select(r)
    assert revs[2] not in out["window"] and out["window"] == revs[3:]


def test_a_covered_pair_change_is_keyed_by_its_head(repo) -> None:
    # A <base>...<head> change's note sits on its head; the run covers it by target, not by change id (C1 F3).
    r, revs = repo
    git(r, "checkout", "-q", "-b", "side")
    (r / "app.py").write_text("side\n")
    git(r, "commit", "-qam", "side")
    head = git(r, "rev-parse", "HEAD")
    git(r, "checkout", "-q", "main")
    pair = f"{revs[4]}...{head}"
    note(r, head, items=["pair1"], change=pair)
    assert head in select(r)["window"]
    b = blobs(r)
    data = {"version": 1, "nonce": "1" * 16, "date": "2026-12-01T00:00:00Z",
            "covered": [{"change": pair, "target": head, "blob": b[head]}]}
    commit_files(r, {store.run_file_name(data["date"], data["nonce"]): store.render_run(data)}, "pair covered")
    assert head not in select(r)["window"]


def test_a_note_on_a_blob_is_a_failed_block_and_its_text_never_printed(repo) -> None:
    # K3 trust row 1 (C1 F1): a note on a non-commit passes the marker and summary.py, but is never selected.
    r, revs = repo
    secret = r / "secret.txt"
    secret.write_text("hello secret text\n")
    blob = git(r, "hash-object", "-w", str(secret))
    secret.unlink()
    note(r, blob, items=["x1"])
    result = run_script(WINDOW, r, "select")
    out = json.loads(result.stdout)
    assert blob in out["failed_blocks"] and blob not in out["window"]
    assert "secret" not in result.stdout and "secret" not in result.stderr


def test_a_note_on_an_annotated_tag_is_a_failed_block(repo) -> None:
    # C1 round 2: the tag must not be peeled to its commit, or the time lookup misses it and every run stops.
    r, revs = repo
    git(r, "tag", "-a", "v1", "-m", "tag secret message", revs[0])
    tag = git(r, "rev-parse", "v1")
    note(r, tag, items=["t1"])
    result = run_script(WINDOW, r, "select")
    out = json.loads(result.stdout)
    assert tag in out["failed_blocks"] and tag not in out["window"]
    assert "secret" not in result.stdout and "secret" not in result.stderr


def test_a_marker_naming_another_commit_is_a_failed_block(repo) -> None:
    # K3: a note on X whose marker and block name Y passes summary.py, but is not X's retrospective.
    r, revs = repo
    note(r, revs[0], items=["item1"], change=revs[1])
    out = select(r)
    assert revs[0] in out["failed_blocks"] and revs[0] not in out["window"]


def run_folders(r: Path) -> list[str]:
    state = Path(git(r, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "retro-of-retros"
    replies = r / ".retro-of-retros" / "replies"
    return [p.name for base in (state, replies) if base.exists() for p in base.iterdir()]


def test_a_missing_commit_time_stops_select_and_removes_its_folders(repo, monkeypatch, capsys) -> None:
    import candidates
    import window
    r, _ = repo
    monkeypatch.chdir(r)
    monkeypatch.setattr(candidates, "finished", lambda root, targets: {})
    assert window.main(["select"]) == 2
    err = capsys.readouterr().err
    assert "time can't be read" in err and run_folders(r) == []


def test_any_error_in_select_removes_its_folders_and_names_no_value(repo, monkeypatch, capsys) -> None:
    import candidates
    import window
    r, _ = repo
    monkeypatch.chdir(r)

    def boom(root):
        raise RuntimeError("secret value")

    monkeypatch.setattr(candidates, "line_order", boom)
    assert window.main(["select"]) == 2
    captured = capsys.readouterr()
    assert "RuntimeError" in captured.err and "secret" not in captured.err + captured.out
    assert run_folders(r) == []


@pytest.mark.parametrize("fault", ["timeout", "exit-128", "short"])
def test_select_stops_when_git_cannot_list_the_noted_commits(repo, monkeypatch, capsys, fault) -> None:
    # C1 round 3: a git fault must not read as every note being a failed block (nothing_new, exit 0).
    import candidates
    import window
    r, _ = repo
    monkeypatch.chdir(r)
    real = subprocess.run

    def run(args, *rest, **kwargs):
        if "--batch-check" not in args:
            return real(args, *rest, **kwargs)
        if fault == "timeout":
            raise subprocess.TimeoutExpired(args, 1)
        done = real(args, *rest, **kwargs)
        if fault == "exit-128":      # a full listing, so only the exit code can catch it
            return subprocess.CompletedProcess(args, 128, done.stdout, "")
        rows = done.stdout.splitlines()[:-1]
        return subprocess.CompletedProcess(args, 0, "".join(f"{row}\n" for row in rows), "")

    monkeypatch.setattr(candidates.subprocess, "run", run)
    assert window.main(["select"]) == 2
    captured = capsys.readouterr()
    assert "git couldn't list the noted commits" in captured.err
    assert "item" not in captured.err and "# R" not in captured.err
    assert run_folders(r) == []


def test_select_reports_what_cleanup_left_alone(repo) -> None:
    r, revs = repo
    stray = r / ".retro-of-retros" / "replies" / "not-a-nonce"
    stray.mkdir(parents=True)
    old = time.time() - 48 * 3600
    os.utime(stray, (old, old))
    out = select(r)
    assert any("not-a-nonce" in line for line in out["left_alone"]) and stray.exists()


def test_the_previous_window_falls_back_past_a_run_with_a_bad_part(repo) -> None:
    # D32 (AC61 "The previous window falls back"): the newest run read whole; one with a missing part is skipped.
    r, revs = repo
    b = blobs(r)
    older_name, older = run_record("9" * 16, "2026-12-09T00:00:00Z", revs[:1], b)
    newer_name, newer = run_record("0" * 16, "2026-12-10T00:00:00Z", revs[1:2], b)
    newer = newer.replace('"covered":', '"parts": 1, "covered":', 1)       # part 1 never written
    commit_files(r, {older_name: older, newer_name: newer}, "two runs, the newer missing its part")
    out = select(r)
    assert out["previous"] == revs[:1]
    assert revs[1] in out["window"]                                         # the skipped run covers nothing
    assert any(newer_name.removesuffix(".md") in p for p in out["problems"])


def test_the_previous_window_is_the_newest_run_by_time(repo) -> None:
    r, revs = repo
    b = blobs(r)
    older = run_record("9" * 16, "2026-12-09T00:00:00Z", revs[:1], b)[1]
    newer = run_record("0" * 16, "2026-12-10T00:00:00Z", revs[1:2], b)[1]
    # File names that sort the other way round from the dates inside them: only the date may decide.
    commit_files(r, {"runs/20261231T000000Z-ffffff-retro-of-retros.md": older,
                     "runs/20260101T000000Z-000000-retro-of-retros.md": newer}, "two runs")
    assert select(r)["previous"] == revs[1:2]


def test_a_failed_block_is_never_covered_and_is_reported_each_run(repo) -> None:
    r, revs = repo
    note(r, revs[4], items=["x"], good=False)
    first = select(r)
    assert revs[4] not in first["window"] and revs[4] in first["failed_blocks"]
    second = select(r)
    assert revs[4] in second["failed_blocks"]


def test_a_changed_note_on_a_covered_change_is_reported_and_not_counted(repo) -> None:
    r, revs = repo
    b = blobs(r)
    name, text = run_record("1" * 16, "2026-12-01T00:00:00Z", revs, b)
    commit_files(r, {name: text}, "all covered")
    note(r, revs[0], items=["item1"], extra="edited later")
    out = select(r, rc=0)
    assert out["window"] == [] and out["changed_notes"] == [revs[0]]


def test_a_covered_change_is_keyed_by_its_target(repo) -> None:
    r, revs = repo
    b = blobs(r)
    name, text = run_record("1" * 16, "2026-12-01T00:00:00Z", [revs[0]], b)
    commit_files(r, {name: text}, "c1 covered")
    assert revs[0] not in select(r)["window"]


def test_with_no_new_change_it_says_so_and_leaves_no_folder(repo) -> None:
    r, revs = repo
    b = blobs(r)
    name, text = run_record("1" * 16, "2026-12-01T00:00:00Z", revs, b)
    commit_files(r, {name: text}, "all covered")
    out = select(r)
    assert out["window"] == [] and out["nothing_new"] is True
    assert not list((r / ".retro-of-retros" / "replies").glob("*"))


def test_a_malformed_run_file_is_skipped_and_reported(repo) -> None:
    r, _ = repo
    commit_files(r, {"runs/20261201T000000Z-zzzzzz-retro-of-retros.md": "nope"}, "bad run file")
    out = select(r)
    assert any("runs/20261201T000000Z-zzzzzz" in p for p in out["problems"])


def test_finished_is_the_target_commit_time_in_utc(repo) -> None:
    r, revs = repo
    out = select(r)
    state = Path(git(r, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "retro-of-retros" / out["nonce"]
    window = json.loads((state / "window.json").read_text())
    assert window["changes"][revs[0]]["finished"].endswith("Z")
    assert window["changes"][revs[0]]["items"] == ["item1"]
    import recordplan
    assert recordplan.check_window(window) == []      # the contract plan 2's record reads (risk-assessor R5)


def test_finished_is_the_committer_time_not_the_author_time(repo) -> None:
    # P4-A4, K13 (C1 F4): the committer time, moved to UTC.
    r, _ = repo
    (r / "app.py").write_text("late\n")
    env = {**os.environ, **ENV, "GIT_AUTHOR_DATE": "2020-01-01T00:00:00+0000",
           "GIT_COMMITTER_DATE": "2021-06-15T12:34:56+0200"}
    subprocess.run(["git", "-C", str(r), "commit", "-qam", "late"], check=True, env=env)
    late = git(r, "rev-parse", "HEAD")
    note(r, late, items=["late1"])
    out = select(r)
    state = Path(git(r, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "retro-of-retros" / out["nonce"]
    window = json.loads((state / "window.json").read_text())
    assert window["changes"][late]["finished"] == "2021-06-15T10:34:56Z"
