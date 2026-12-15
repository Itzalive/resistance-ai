"""#132 D34, AC62: `fetch` stops first when the sandbox makes `.git/worktrees` read-only, and prints the exact
`sandbox.excludedCommands` entries for this installation."""
from __future__ import annotations

import json
import os
import stat
import tempfile
from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import (BRANCH, PROPOSALS, clone, commit_files, git, init_repo, meta, proposal_text, proposals,
                           with_origin)
from test_proposals_record import ready  # noqa: F401  (fixture: a checkout with an origin and a judged run)

import proposals as proposals_py  # noqa: E402
import runfolders  # noqa: E402

SCRIPT = PROPOSALS.resolve()
ENTRIES = [f'python3 "{SCRIPT}" {sub}' for sub in
           ("fetch", "record *", "push", "decide *", "resolve *", "sync *", "file *", "drop-run *")]
ORIGIN_REF = f"refs/remotes/origin/{BRANCH}"


def common(repo: Path) -> Path:
    return Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def probes(repo: Path) -> list[Path]:
    return sorted((common(repo) / "worktrees").glob("retro-probe-*"))


@pytest.fixture
def blocked(monkeypatch) -> list[str]:
    """`os.mkdir` refuses anything at or under a `worktrees` directory, as the sandbox's read-only mount does; the
    attempted paths are recorded."""
    tried: list[str] = []
    real = os.mkdir

    def mkdir(path, *args, **kwargs):
        path = Path(path)
        if "worktrees" in path.parts:
            tried.append(str(path))
            raise PermissionError(13, "Read-only file system", str(path))
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "mkdir", mkdir)
    return tried


def fetch_in_process(repo: Path, monkeypatch, capsys) -> tuple[int, str, str]:
    monkeypatch.chdir(repo)
    code = proposals_py.main(["fetch"])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def printed_entries(stderr: str) -> list[str]:
    arrays = [line[line.index("["):] for line in stderr.splitlines() if "[" in line]
    assert len(arrays) == 1, stderr
    return json.loads(arrays[0])


def test_a_read_only_worktrees_directory_stops_fetch_first_and_prints_the_exact_entries(
        tmp_path: Path, blocked, monkeypatch, capsys) -> None:
    a = init_repo(tmp_path / "a")
    with_origin(a, tmp_path)
    leftover = common(a) / "retro-proposals-wt-0123456789abcdef"
    leftover.mkdir()                                   # fetch's first write would remove it
    code, out, err = fetch_in_process(a, monkeypatch, capsys)
    assert code == 1 and out == ""
    assert "D34" in err and "`.git/worktrees`" in err and "read-only" in err
    entries = printed_entries(err)
    assert entries == ENTRIES
    for entry in entries:
        path = entry.split('"')[1]
        assert entry.startswith('python3 "/') and "*" not in path and Path(path) == SCRIPT
    assert blocked and all(Path(p).is_relative_to(common(a) / "worktrees") for p in blocked)
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""
    assert leftover.is_dir()
    assert probes(a) == []


def test_a_blocked_fetch_fetches_and_merges_nothing(tmp_path: Path, monkeypatch, capsys) -> None:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    commit_files(b, {"runs/x.md": "---\n{}\n---\n"}, "b moves on")
    git(b, "push", "-q", "origin", BRANCH)
    tracking, local = git(a, "rev-parse", ORIGIN_REF), git(a, "rev-parse", BRANCH)
    assert git(origin, "rev-parse", BRANCH) != tracking          # origin's branch moved
    real = os.mkdir

    def mkdir(path, *args, **kwargs):
        if "worktrees" in Path(path).parts:
            raise PermissionError(13, "Read-only file system", str(path))
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "mkdir", mkdir)
    code, out, err = fetch_in_process(a, monkeypatch, capsys)
    assert code == 1 and out == "" and "D34" in err
    assert git(a, "rev-parse", ORIGIN_REF) == tracking
    assert git(a, "rev-parse", BRANCH) == local


def test_each_entry_ends_in_a_star_only_when_its_subcommand_takes_arguments() -> None:
    parser = proposals_py.parser_for()
    for entry in proposals_py.sandbox_entries():
        sub = entry.split('" ', 1)[1].removesuffix(" *")
        try:
            parser.parse_args([sub])
            bare = True
        except SystemExit:
            bare = False
        assert entry.endswith(" *") != bare, entry


def test_the_probe_never_remains_after_a_fetch(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"))}, "b moves on")
    git(b, "push", "-q", "origin", BRANCH)
    commit_files(a, {"proposals/20261212-cccccc.md": proposal_text(meta(id="20261212-cccccc"))}, "a moves on")
    proposals(a, "fetch")                              # a real merge through a worktree
    assert git(a, "rev-parse", f"{BRANCH}^2") == git(a, "rev-parse", ORIGIN_REF)
    assert probes(a) == [] and probes(b) == []


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores a directory's write bit")
def test_a_chmod_read_only_worktrees_directory_stops_fetch(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    with_origin(a, tmp_path)
    worktrees = common(a) / "worktrees"
    worktrees.mkdir(exist_ok=True)
    worktrees.chmod(stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
    try:
        result = proposals(a, "fetch", rc=1)
    finally:
        worktrees.chmod(0o755)
    assert printed_entries(result.stderr) == ENTRIES and result.stdout == ""
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""
    assert probes(a) == []


@pytest.mark.parametrize("where", ["working tree", "temporary directory", "/tmp with TMPDIR elsewhere"])
def test_a_script_the_sandbox_can_write_gets_no_entries(tmp_path: Path, blocked, monkeypatch, capsys,
                                                        where: str) -> None:
    """An exact-path entry only holds when the sandbox can't rewrite the script (audit round 19): a copy loaded from
    the working tree (`--plugin-dir .`, evals) or from a temporary directory would run unsandboxed whatever it held."""
    a = init_repo(tmp_path / "a")
    with_origin(a, tmp_path)
    if where == "working tree":            # `a` is under the real temporary directory: move that elsewhere
        monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path / "elsewhere-tmp"))
        base = a
    elif where == "temporary directory":
        base = Path(tempfile.gettempdir()) / "plugin-copy"
    else:                                   # audit round 20: a literal /tmp copy while TMPDIR points elsewhere
        monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path / "elsewhere-tmp"))
        base = Path("/tmp/plugin-copy")
        where = "temporary directory"
    monkeypatch.setattr(proposals_py, "__file__", str(base / "skills/running-retro-of-retros/scripts/proposals.py"))
    code, out, err = fetch_in_process(a, monkeypatch, capsys)
    assert code == 1 and out == ""
    assert "D34" in err and "sandbox can write" in err and "no entries" in err
    assert f"proposals.py is in the {where}," in err
    assert "[" not in err and "excludedCommands entries (" not in err
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


# --- D35, AC64: record --check at step 1; every writing command probes first ------------------------------------

PID = "20261212-abcdef"
RUN_FILE = "runs/20261212T100000Z-abcdef-retro-of-retros.md"


def run_in_process(repo: Path, monkeypatch, capsys, *argv: str) -> tuple[int, str, str]:
    monkeypatch.chdir(repo)
    code = proposals_py.main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_record_check_passes_where_a_worktree_can_be_made_and_needs_no_run(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    with_origin(a, tmp_path)
    result = proposals(a, "record", "--check")
    assert result.stdout == "proposals: record: the sandbox lets proposals.py record write\n"
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""
    assert probes(a) == [] and not (a / ".retro-of-retros").exists()


def test_record_check_reads_no_run(tmp_path: Path, monkeypatch, capsys) -> None:
    a = init_repo(tmp_path / "a")

    def never(*args, **kwargs):
        raise AssertionError("record --check read a run")

    for name in ("open_run", "load_state", "read_regular", "finish"):
        monkeypatch.setattr(runfolders, name, never)
    code, out, _ = run_in_process(a, monkeypatch, capsys, "record", "--check")
    assert code == 0 and "lets proposals.py record write" in out


def test_record_needs_run_or_check(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    assert proposals(a, "record", rc=2).returncode == 2
    assert proposals(a, "record", "--check", "--run", "0123456789abcdef", rc=2).returncode == 2


def test_a_blocked_record_check_exits_1_with_the_entries(tmp_path: Path, blocked, monkeypatch, capsys) -> None:
    a = init_repo(tmp_path / "a")
    with_origin(a, tmp_path)
    code, out, err = run_in_process(a, monkeypatch, capsys, "record", "--check")
    assert code == 1 and out == "" and "D34" in err and "read-only" in err
    assert printed_entries(err) == ENTRIES
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


def test_a_blocked_record_writes_nothing_and_keeps_the_run(ready, blocked, monkeypatch, capsys) -> None:
    repo, run = ready
    before = git(repo, "rev-parse", BRANCH)
    code, out, err = run_in_process(repo, monkeypatch, capsys, "record", "--run", run.nonce)
    assert code == 1 and out == "" and printed_entries(err) == ENTRIES
    assert git(repo, "rev-parse", BRANCH) == before and run.state.is_dir()


def test_a_blocked_decide_writes_nothing(tmp_path: Path, blocked, monkeypatch, capsys) -> None:
    a = init_repo(tmp_path / "a")
    proposals(a, "fetch")                    # a subprocess and git's own mkdir: the in-process block doesn't reach
    commit_files(a, {f"proposals/{PID}.md": proposal_text(meta(id=PID))}, "add")
    before = git(a, "rev-parse", BRANCH)
    code, out, err = run_in_process(a, monkeypatch, capsys, "decide", PID, "accepted")
    assert code == 1 and out == "" and printed_entries(err) == ENTRIES
    assert git(a, "rev-parse", BRANCH) == before


@pytest.mark.parametrize("argv", [["push"], ["decide", PID, "rejected"], ["resolve", PID, "--take", "local"],
                                  ["sync", "--closed", PID], ["file", PID, "--issue", "7"], ["drop-run", RUN_FILE],
                                  ["record", "--run", "0123456789abcdef"]])
def test_every_writing_command_probes_before_anything_else(tmp_path: Path, blocked, monkeypatch, capsys,
                                                           argv: list[str]) -> None:
    # A bare checkout with no proposals branch: each command would stop on something else (exit 2) without the probe.
    a = init_repo(tmp_path / "a")
    code, out, err = run_in_process(a, monkeypatch, capsys, *argv)
    assert code == 1 and out == "" and printed_entries(err) == ENTRIES


@pytest.mark.parametrize("argv", [["list"], ["sync", "--list"], ["file", PID, "--draft", "out"]])
def test_commands_that_only_read_skip_the_probe(tmp_path: Path, blocked, monkeypatch, capsys, argv: list[str]) -> None:
    a = init_repo(tmp_path / "a")
    _code, _out, err = run_in_process(a, monkeypatch, capsys, *argv)
    assert "D34" not in err and blocked == []
