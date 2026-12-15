"""#132 runfolders.py: the run's state and replies folders (D29)."""
from __future__ import annotations

import json
import os
import stat
import time
from pathlib import Path

import pytest

from retro_support import git, init_repo

import runfolders  # noqa: E402


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return init_repo(tmp_path / "repo")


def common(repo: Path) -> Path:
    return Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def test_a_new_run_makes_both_folders_private(repo: Path) -> None:
    run = runfolders.create(repo)
    assert len(run.nonce) == 16 and all(c in "0123456789abcdef" for c in run.nonce)
    assert run.state == common(repo) / "retro-of-retros" / run.nonce
    assert run.replies == repo / ".retro-of-retros" / "replies" / run.nonce
    for folder in (run.state, run.replies):
        assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert json.loads((run.state / "run.json").read_text())["nonce"] == run.nonce
    assert not (run.replies / "run.json").exists()


def test_two_runs_get_different_nonces(repo: Path) -> None:
    assert runfolders.create(repo).nonce != runfolders.create(repo).nonce


@pytest.mark.parametrize("nonce", ["0123456789abcde", "0123456789ABCDEF", "../../etc/passwd0", "0123456789abcdefg", ""])
def test_a_malformed_nonce_is_refused(repo: Path, nonce: str) -> None:
    with pytest.raises(runfolders.RunError, match="malformed nonce"):
        runfolders.open_run(repo, nonce)


def test_a_nonce_with_no_run_json_is_refused(repo: Path) -> None:
    other = "0123456789abcdef"
    (common(repo) / "retro-of-retros" / other).mkdir(parents=True)
    with pytest.raises(runfolders.RunError, match="run.json"):
        runfolders.open_run(repo, other)


def test_exclude_holds_the_line_once(repo: Path) -> None:
    (common(repo) / "info").exists() and (common(repo) / "info" / "exclude").unlink()
    runfolders.create(repo)
    runfolders.create(repo)
    lines = (common(repo) / "info" / "exclude").read_text().splitlines()
    assert lines.count("/.retro-of-retros/") == 1
    assert git(repo, "status", "--porcelain") == ""


def test_info_is_created_when_missing(repo: Path) -> None:
    import shutil
    shutil.rmtree(common(repo) / "info", ignore_errors=True)
    runfolders.create(repo)
    assert "/.retro-of-retros/" in (common(repo) / "info" / "exclude").read_text()


def test_misnamed_and_symlinked_replies_are_refused(repo: Path, tmp_path: Path) -> None:
    run = runfolders.create(repo)
    (run.replies / "grouper-1-1.json").write_text("{}")
    (run.replies / "notes.json").write_text("{}")
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    (run.replies / "judge-1-1.json").symlink_to(outside)
    assert runfolders.read_reply(run, "grouper", 1, 1) == "{}"
    with pytest.raises(runfolders.RunError, match="symlink"):
        runfolders.read_reply(run, "judge", 1, 1)
    assert runfolders.unexpected_replies(run) == ["notes.json"]


def test_a_missing_reply_reads_as_none(repo: Path) -> None:
    assert runfolders.read_reply(runfolders.create(repo), "grouper", 1, 1) is None


def age(path: Path, hours: float) -> None:
    old = time.time() - hours * 3600
    os.utime(path, (old, old))


def test_cleanup_removes_only_old_nonce_directories(repo: Path) -> None:
    for base in (repo / ".retro-of-retros" / "replies", common(repo) / "retro-of-retros"):
        base.mkdir(parents=True, exist_ok=True)
        (base / "aaaaaaaaaaaaaaaa").mkdir()
        age(base / "aaaaaaaaaaaaaaaa", 25)
        (base / "bbbbbbbbbbbbbbbb").mkdir()
        age(base / "bbbbbbbbbbbbbbbb", 1)
        (base / "not-a-nonce").mkdir()
        age(base / "not-a-nonce", 48)
    reported = runfolders.cleanup(repo)
    for base in (repo / ".retro-of-retros" / "replies", common(repo) / "retro-of-retros"):
        assert not (base / "aaaaaaaaaaaaaaaa").exists()
        assert (base / "bbbbbbbbbbbbbbbb").exists() and (base / "not-a-nonce").exists()
    assert sum("not-a-nonce" in line for line in reported) == 2


def test_cleanup_never_follows_a_nonce_named_symlink(repo: Path, tmp_path: Path) -> None:
    target = tmp_path / "keep"
    target.mkdir()
    (target / "file").write_text("x")
    base = repo / ".retro-of-retros" / "replies"
    base.mkdir(parents=True)
    link = base / "cccccccccccccccc"
    link.symlink_to(target)
    os.utime(target, (time.time() - 90000,) * 2)
    os.utime(link, (time.time() - 90000,) * 2, follow_symlinks=False)
    reported = runfolders.cleanup(repo)
    assert (target / "file").exists()
    assert any("cccccccccccccccc" in line and "not a real directory" in line for line in reported)


@pytest.mark.parametrize("case", ["dot-symlink", "replies-symlink", "state-symlink", "dot-file", "replies-file", "tracked"])
def test_an_unsafe_folder_stops_before_any_delete(repo: Path, tmp_path: Path, case: str) -> None:
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "aaaaaaaaaaaaaaaa").mkdir(parents=True)
    dot = repo / ".retro-of-retros"
    if case == "dot-symlink":
        dot.symlink_to(elsewhere)
    elif case == "replies-symlink":
        dot.mkdir()
        (dot / "replies").symlink_to(elsewhere)
    elif case == "state-symlink":
        (common(repo) / "retro-of-retros").symlink_to(elsewhere)
    elif case == "dot-file":
        dot.write_text("x")
    elif case == "replies-file":
        dot.mkdir()
        (dot / "replies").write_text("x")
    elif case == "tracked":
        (dot / "replies").mkdir(parents=True)
        (dot / "keep").write_text("x")
        git(repo, "add", "-f", ".retro-of-retros/keep")
        git(repo, "commit", "-qm", "tracked")
    age(elsewhere / "aaaaaaaaaaaaaaaa", 30)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.cleanup(repo)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.create(repo)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.open_run(repo, "aaaaaaaaaaaaaaaa")
    assert (elsewhere / "aaaaaaaaaaaaaaaa").exists()


def test_finish_removes_only_this_runs_folders(repo: Path) -> None:
    run, other = runfolders.create(repo), runfolders.create(repo)
    runfolders.finish(run)
    assert not run.state.exists() and not run.replies.exists()
    assert other.state.exists() and other.replies.exists()


def test_finish_refuses_when_the_folder_became_unsafe(repo: Path, tmp_path: Path) -> None:
    run = runfolders.create(repo)
    keep = tmp_path / "keep"
    keep.mkdir()
    import shutil
    shutil.rmtree(repo / ".retro-of-retros" / "replies")
    (repo / ".retro-of-retros" / "replies").symlink_to(keep)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.finish(run)
    assert keep.exists()


def test_run_json_records_calls(repo: Path) -> None:
    run = runfolders.create(repo)
    runfolders.record_call(run, "grouper", 1, sent=["0123456789ab:1"], attempt=1)
    runfolders.record_call(run, "grouper", 1, sent=["0123456789ab:1"], attempt=2)
    data = json.loads((run.state / "run.json").read_text())
    assert data["calls"]["grouper"]["1"] == {"sent": ["0123456789ab:1"], "attempts": [1, 2]}


# --- checkpoint C1 additions, proven by mutation ---

def test_a_run_json_naming_another_nonce_is_refused(repo: Path) -> None:
    run = runfolders.create(repo)
    other = "e" * 16 if run.nonce != "e" * 16 else "f" * 16
    (common(repo) / "retro-of-retros" / other).mkdir()
    (common(repo) / "retro-of-retros" / other / "run.json").write_text(json.dumps({"nonce": run.nonce}))
    with pytest.raises(runfolders.RunError, match="run.json"):
        runfolders.open_run(repo, other)
    assert runfolders.open_run(repo, run.nonce).state == run.state


@pytest.mark.parametrize("make", [Path.mkdir, os.mkfifo], ids=["directory", "fifo"])
def test_a_reply_that_is_not_a_regular_file_is_refused(repo: Path, make) -> None:
    run = runfolders.create(repo)
    make(run.replies / "judge-1-1.json")
    with pytest.raises(runfolders.RunError, match="regular"):
        runfolders.read_reply(run, "judge", 1, 1)


@pytest.mark.parametrize("kind, n, attempt", [("judge", 1, 3), ("judge", 0, 1), ("other", 1, 1), ("judge", "1", 1),
                                              ("judge", 1, "1"), ("judge", "1/../../x", 1)])
def test_a_malformed_reply_name_is_refused(repo: Path, kind: str, n: object, attempt: object) -> None:
    run = runfolders.create(repo)
    with pytest.raises(runfolders.RunError, match="malformed"):
        runfolders.read_reply(run, kind, n, attempt)


def test_finish_refuses_a_run_whose_paths_are_not_its_nonces(repo: Path, tmp_path: Path) -> None:
    run = runfolders.create(repo)
    keep = tmp_path / "keep"
    keep.mkdir()
    with pytest.raises(runfolders.RunError, match="malformed"):
        runfolders.finish(runfolders.Run(repo, run.nonce, keep, run.replies))
    assert keep.exists() and run.state.exists()


def test_create_reports_what_cleanup_left_alone(repo: Path) -> None:
    base = repo / ".retro-of-retros" / "replies"
    base.mkdir(parents=True)
    (base / "not-a-nonce").mkdir()
    age(base / "not-a-nonce", 48)
    run = runfolders.create(repo)
    assert any("not-a-nonce" in line for line in run.left_alone)
    assert (base / "not-a-nonce").exists()


def test_check_safe_refuses_when_git_cannot_answer(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    real = runfolders.subprocess.run

    def broken(argv, *args, **kwargs):
        if "ls-files" in argv:
            return runfolders.subprocess.CompletedProcess(argv, 128, "", "fatal: broken")
        return real(argv, *args, **kwargs)

    monkeypatch.setattr(runfolders.subprocess, "run", broken)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.check_safe(repo)
