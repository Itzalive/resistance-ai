"""#132 D35, AC63, AC65: every git that proposals.py starts runs with no repository hooks and no fsmonitor, and
proposals.py refuses a git, interpreter or config file the sandbox can write. Its writing commands run outside the
sandbox (D34), so a hook, a program or a config file a sandboxed command wrote would otherwise run unsandboxed."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, branch_files, git, init_repo, proposals
from test_proposals_record import ready  # noqa: F401  (fixture: a checkout with an origin and a judged run)

import branchops  # noqa: E402
import proposals as proposals_py  # noqa: E402

HOOKS = ("post-checkout", "post-commit", "post-merge", "pre-push", "reference-transaction", "pre-commit")


def plant_hooks(repo: Path, marker: Path) -> None:
    """Husky-style: `core.hooksPath` names a working-tree folder, which a sandboxed command can write."""
    folder = repo / ".husky" / "_"
    folder.mkdir(parents=True)
    for name in HOOKS:
        hook = folder / name
        hook.write_text(f"#!/bin/sh\necho {name} >> '{marker}'\n", encoding="utf-8")
        hook.chmod(0o755)
    git(repo, "config", "core.hooksPath", ".husky/_")


def test_the_planted_hooks_fire_for_a_plain_git(tmp_path: Path, ready) -> None:
    # Guard: the setup works, so the test below proves proposals.py turned the hooks off.
    repo, _run = ready
    marker = tmp_path / "marker"
    plant_hooks(repo, marker)
    git(repo, "worktree", "add", "-q", "--detach", str(tmp_path / "plain-wt"), BRANCH)
    assert "post-checkout" in marker.read_text(encoding="utf-8")


def test_no_hook_runs_in_fetch_record_decide_or_push(tmp_path: Path, ready) -> None:
    repo, run = ready
    origin = tmp_path / "origin.git"
    marker = tmp_path / "marker"
    plant_hooks(repo, marker)
    proposals(repo, "fetch")
    assert not marker.exists()
    proposals(repo, "record", "--run", run.nonce)               # worktree add, commit, update-ref, push
    assert not marker.exists()
    pid = next(n for n in branch_files(repo) if n.startswith("proposals/"))[len("proposals/"):-len(".md")]
    proposals(repo, "decide", pid, "accepted")                   # a commit through a worktree, then a push
    assert not marker.exists()
    proposals(repo, "push")
    assert git(origin, "rev-parse", BRANCH) == git(repo, "rev-parse", BRANCH)
    assert not marker.exists()


def test_the_settings_are_appended_to_config_already_in_the_environment(monkeypatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.name")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "kept")
    for n in (1, 2):
        monkeypatch.delenv(f"GIT_CONFIG_KEY_{n}", raising=False)
        monkeypatch.delenv(f"GIT_CONFIG_VALUE_{n}", raising=False)
    for name in ("GIT_EDITOR", "GIT_SEQUENCE_EDITOR", "GIT_TERMINAL_PROMPT"):
        monkeypatch.setenv(name, "vi")
    branchops.no_hooks_env()
    branchops.no_hooks_env()                                     # twice: nothing is added again
    assert os.environ["GIT_CONFIG_COUNT"] == "3"
    pairs = [(os.environ[f"GIT_CONFIG_KEY_{n}"], os.environ[f"GIT_CONFIG_VALUE_{n}"]) for n in range(3)]
    assert pairs == [("user.name", "kept"), ("core.hooksPath", "/dev/null"), ("core.fsmonitor", "false")]
    assert (os.environ["GIT_EDITOR"], os.environ["GIT_SEQUENCE_EDITOR"], os.environ["GIT_TERMINAL_PROMPT"]) == \
        ("true", "true", "0")


def test_an_inherited_hooks_path_still_runs_no_hook(tmp_path: Path, ready) -> None:
    # R46: the settings go after the inherited pairs, so the later (ours) wins over an inherited core.hooksPath.
    repo, run = ready
    marker = tmp_path / "marker"
    plant_hooks(repo, marker)
    git(repo, "config", "--unset", "core.hooksPath")
    inherited = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.hooksPath",
                 "GIT_CONFIG_VALUE_0": str(repo / ".husky" / "_")}
    git(repo, "-c", "core.hooksPath=" + str(repo / ".husky" / "_"), "worktree", "add", "-q", "--detach",
        str(tmp_path / "guard-wt"), BRANCH)
    assert marker.exists()                                       # guard: that setting runs the planted hooks
    marker.unlink()
    proposals(repo, "record", "--run", run.nonce, env=inherited)
    assert not marker.exists()


# --- AC65: a git, interpreter or config file the sandbox can write is refused ------------------------------------

def test_an_included_config_file_in_the_working_tree_is_refused(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    (a / ".gitconfig").write_text("[user]\n\tname = planted\n", encoding="utf-8")
    git(a, "config", "include.path", "../.gitconfig")
    result = proposals(a, "fetch", rc=1)
    assert result.stderr.startswith("proposals: D35:") and ".gitconfig" in result.stderr
    assert "working tree" in result.stderr and result.stdout == ""
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


def test_a_git_on_path_in_the_working_tree_is_refused_and_never_run(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    marker = tmp_path / "ran"
    bin_dir = a / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "git"
    fake.write_text(f"#!/bin/sh\necho ran >> '{marker}'\nexec /usr/bin/env -u PATH git \"$@\"\n", encoding="utf-8")
    fake.chmod(0o755)
    result = proposals(a, "list", rc=1, env={"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"})
    assert result.stderr.startswith("proposals: D35:") and str(fake) in result.stderr
    assert not marker.exists()


def test_a_python_prefix_in_the_working_tree_is_refused(tmp_path: Path, monkeypatch, capsys) -> None:
    a = init_repo(tmp_path / "a")
    monkeypatch.setattr(sys, "prefix", str(a / ".venv"))
    monkeypatch.chdir(a)
    code = proposals_py.main(["list"])
    err = capsys.readouterr().err
    assert code == 1 and err.startswith("proposals: D35:") and ".venv" in err


def test_the_repositorys_own_config_and_a_global_file_the_environment_names_are_allowed(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")                                # its .git/config is under the temporary directory
    own = tmp_path / "global.gitconfig"
    own.write_text("[user]\n\tname = mine\n", encoding="utf-8")
    proposals(a, "fetch", env={"GIT_CONFIG_GLOBAL": str(own)})
    proposals(a, "list", env={"GIT_CONFIG_GLOBAL": str(own)})


def test_main_sets_the_environment_before_any_git(tmp_path: Path, monkeypatch, capsys) -> None:
    seen: list[str | None] = []
    real = branchops.subprocess.run

    def run(argv, *args, **kwargs):
        if argv and argv[0] == "git":
            count = int(os.environ.get("GIT_CONFIG_COUNT", "0"))
            seen.append(next((os.environ[f"GIT_CONFIG_VALUE_{n}"] for n in range(count)
                              if os.environ.get(f"GIT_CONFIG_KEY_{n}") == "core.hooksPath"), None))
        return real(argv, *args, **kwargs)

    git(tmp_path, "init", "-q")
    monkeypatch.setattr(branchops.subprocess, "run", run)
    monkeypatch.chdir(tmp_path)
    proposals_py.main(["list"])
    capsys.readouterr()
    assert seen and set(seen) == {"/dev/null"}



def test_no_fsmonitor_runs_in_fetch_record_decide_or_push(tmp_path: Path, ready) -> None:
    # Audit round 21: AC63's `core.fsmonitor=false` has its own case.
    a, run = ready
    marker = tmp_path / "fsmonitor-ran"
    monitor = a / ".husky" / "fsmonitor"
    monitor.parent.mkdir(parents=True, exist_ok=True)
    monitor.write_text(f"#!/bin/sh\necho fsmonitor >> '{marker}'\nexit 1\n", encoding="utf-8")
    monitor.chmod(0o755)
    git(a, "config", "core.fsmonitor", str(monitor))
    git(a, "status", "--porcelain")                     # guard: a plain git runs it
    assert marker.exists()
    marker.unlink()
    proposals(a, "fetch")
    proposals(a, "record", "--run", run.nonce)
    pid = next(name[len("proposals/"):-len(".md")] for name in branch_files(a) if name.startswith("proposals/"))
    proposals(a, "decide", pid, "accepted")
    proposals(a, "push")
    assert not marker.exists()


def test_an_ssh_on_path_in_the_working_tree_is_refused_and_never_run(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    marker = tmp_path / "ran"
    bin_dir = a / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "ssh"
    fake.write_text(f"#!/bin/sh\necho ran >> '{marker}'\n", encoding="utf-8")
    fake.chmod(0o755)
    result = proposals(a, "fetch", rc=1, env={"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"})
    assert result.stderr.startswith("proposals: D35:") and str(fake) in result.stderr
    assert not marker.exists()


def test_a_python_interpreter_in_the_working_tree_is_refused(tmp_path: Path, monkeypatch, capsys) -> None:
    a = init_repo(tmp_path / "a")
    monkeypatch.setattr(sys, "executable", str(a / ".venv" / "bin" / "python3"))
    monkeypatch.chdir(a)
    code = proposals_py.main(["list"])
    err = capsys.readouterr().err
    assert code == 1 and err.startswith("proposals: D35:") and "python3" in err


def test_an_included_config_file_in_the_temporary_directory_is_refused(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    planted = tmp_path / "planted.gitconfig"                     # outside the working tree, inside the temp dir
    planted.write_text("[user]\n\tname = planted\n", encoding="utf-8")
    git(a, "config", "include.path", str(planted))
    result = proposals(a, "fetch", rc=1)
    assert result.stderr.startswith("proposals: D35:") and str(planted) in result.stderr
    assert "temporary directory" in result.stderr
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


# --- code review round 4: inherited git settings can't switch the hooks back on ----------------------------------

def _record_runs_no_hook(tmp_path: Path, ready, env: dict) -> None:
    repo, run = ready
    marker = tmp_path / "marker"
    plant_hooks(repo, marker)
    git(repo, "config", "--unset", "core.hooksPath")
    hooks = str(repo / ".husky" / "_")
    env = {name: value.replace("<hooks>", hooks) for name, value in env.items()}
    git(repo, "-c", f"core.hooksPath={hooks}", "worktree", "add", "-q", "--detach", str(tmp_path / "guard-wt"),
        BRANCH)
    assert marker.exists()                                       # guard: that setting runs the planted hooks
    marker.unlink()
    proposals(repo, "record", "--run", run.nonce, env=env)
    assert not marker.exists()


def test_a_later_inherited_hooks_path_after_ours_still_runs_no_hook(tmp_path: Path, ready) -> None:
    _record_runs_no_hook(tmp_path, ready, {
        "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "core.hooksPath", "GIT_CONFIG_VALUE_0": "/dev/null",
        "GIT_CONFIG_KEY_1": "core.hooksPath", "GIT_CONFIG_VALUE_1": "<hooks>"})


def test_inherited_command_line_config_still_runs_no_hook(tmp_path: Path, ready) -> None:
    _record_runs_no_hook(tmp_path, ready, {"GIT_CONFIG_PARAMETERS": "'core.hookspath'='<hooks>'"})


def test_a_negative_or_unreadable_count_counts_as_none(monkeypatch) -> None:
    for count in ("-1", "x"):
        monkeypatch.setenv("GIT_CONFIG_COUNT", count)
        for n in (-1, 0, 1):
            monkeypatch.delenv(f"GIT_CONFIG_KEY_{n}", raising=False)
            monkeypatch.delenv(f"GIT_CONFIG_VALUE_{n}", raising=False)
        branchops.no_hooks_env()
        assert os.environ["GIT_CONFIG_COUNT"] == "2"
        assert [(os.environ[f"GIT_CONFIG_KEY_{n}"], os.environ[f"GIT_CONFIG_VALUE_{n}"]) for n in (0, 1)] == \
            list(branchops.NO_HOOKS)
        assert "GIT_CONFIG_KEY_-1" not in os.environ


# --- survivability round 1: two weak tests ----------------------------------------------------------------------

def test_a_working_tree_file_named_config_is_still_refused(tmp_path: Path) -> None:
    # Only the repository's own config files are allowed, not any file that happens to be named `config` (R45).
    a = init_repo(tmp_path / "a")
    planted = a / ".husky" / "config"
    planted.parent.mkdir()
    planted.write_text("[user]\n\tname = planted\n", encoding="utf-8")
    git(a, "config", "include.path", "../.husky/config")
    result = proposals(a, "fetch", rc=1)
    assert result.stderr.startswith("proposals: D35:") and ".husky/config" in result.stderr
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


def test_a_git_reached_through_a_symlink_from_outside_is_refused(tmp_path: Path) -> None:
    # The resolved path counts too: a PATH folder outside every writable place that links into the tree (R44).
    a = init_repo(tmp_path / "a")
    marker = tmp_path / "ran"
    planted = a / "bin" / "git"
    planted.parent.mkdir()
    planted.write_text(f"#!/bin/sh\necho ran >> '{marker}'\n", encoding="utf-8")
    planted.chmod(0o755)
    outside = Path.home() / ".cache" / f"retro-test-{os.getpid()}-{tmp_path.name}"
    outside.mkdir(parents=True)
    try:
        (outside / "git").symlink_to(planted)
        result = proposals(a, "list", rc=1, env={"PATH": f"{outside}{os.pathsep}{os.environ['PATH']}"})
        assert result.stderr.startswith("proposals: D35:") and "working tree" in result.stderr
        assert not marker.exists()
    finally:
        (outside / "git").unlink(missing_ok=True)
        outside.rmdir()
