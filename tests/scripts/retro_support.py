"""Shared helpers for the #132 proposals-store and routine tests."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skills" / "running-retro-of-retros" / "scripts"
PROPOSALS = SCRIPTS / "proposals.py"
WINDOW = SCRIPTS / "window.py"
BRANCH = "retrospective-proposals"
NOW = "2026-12-12T10:00:00Z"
ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@example.com", "RETRO_NOW": NOW}
# Hermetic git: drop config injected through the environment and the global and system files (a sandbox's or a
# developer's url.*.insteadOf would send the tests' ssh://git@github.com/o/n.git origin to a real host).
HERMETIC = {"GIT_CONFIG_COUNT": "0", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
ENV.update(HERMETIC)

sys.path.insert(0, str(SCRIPTS))


@pytest.fixture(autouse=True)
def hermetic_git(monkeypatch) -> None:
    """Autouse in every module that imports it: in-process git calls get HERMETIC, as subprocesses get ENV."""
    for key, value in HERMETIC.items():
        monkeypatch.setenv(key, value)


def git(cwd: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                            env={**os.environ, **ENV})
    if check:
        assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false"),
                       ("protocol.file.allow", "always")):
        git(path, "config", key, value)
    (path / "app.py").write_text("x = 1\n", encoding="utf-8")
    (path / "skills" / "a").mkdir(parents=True)
    (path / "skills" / "a" / "SKILL.md").write_text("# a\n", encoding="utf-8")
    (path / "RISK.md").write_text("| Area | Paths | Lenses | Why |\n|---|---|---|---|\n"
                                  "| Hooks | `hooks/**` | agent-actions | x |\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "init")
    return path


URL = "ssh://git@github.com/o/n.git"   # K8 refuses a bare path, so tests reach the bare origin through a fake ssh


def fake_ssh(origin: Path) -> Path:
    """An ssh stand-in that ignores the host and runs git's own command against the local bare origin."""
    script = origin.parent / f"ssh-{origin.name}.sh"
    script.write_text("#!/bin/sh\n"
                      "while [ \"$#\" -gt 1 ]; do shift; done\n"
                      f"exec sh -c \"$(printf '%s' \"$1\" | sed \"s#'/o/n.git'#'{origin}'#\")\"\n")
    script.chmod(0o755)
    return script


def point_at(repo: Path, origin: Path) -> None:
    git(repo, "remote", "set-url", "origin", URL)
    git(repo, "config", "core.sshCommand", str(fake_ssh(origin)))


def with_origin(repo: Path, tmp: Path, name: str = "origin.git") -> Path:
    origin = tmp / name
    git(tmp, "init", "-q", "--bare", "-b", "main", str(origin))
    # The origin itself refuses any non-fast-forward push or deletion, so a forced push or a reset-and-push fails
    # every test that pushes (P2-R1).
    git(origin, "config", "receive.denyNonFastForwards", "true")
    git(origin, "config", "receive.denyDeletes", "true")
    git(repo, "remote", "add", "origin", URL)
    git(repo, "config", "core.sshCommand", str(fake_ssh(origin)))
    git(repo, "push", "-q", "origin", "main")
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")
    return origin


def clone(origin: Path, path: Path) -> Path:
    git(origin.parent, "clone", "-q", str(origin), str(path))
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        git(path, "config", key, value)
    point_at(path, origin)
    return path


def run_script(script: Path, cwd: Path, *args: str, rc: int | None = 0,
               env: dict | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run([sys.executable, str(script), *args], cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", env={**os.environ, **ENV, **(env or {})}, timeout=300)
    if rc is not None:
        assert result.returncode == rc, f"rc={result.returncode}\n{result.stdout}\n{result.stderr}"
    return result


def proposals(cwd: Path, *args: str, rc: int | None = 0, env: dict | None = None):
    return run_script(PROPOSALS, cwd, *args, rc=rc, env=env)


def branch_files(repo: Path, ref: str = BRANCH) -> dict[str, str]:
    names = git(repo, "ls-tree", "-r", "--name-only", ref).splitlines()
    return {name: git(repo, "show", f"{ref}:{name}") for name in names}


def front(text: str) -> dict:
    assert text.startswith("---\n"), text[:40]
    return json.loads(text.split("\n---\n", 1)[0][4:])


def proposal_text(meta: dict, body: str = "Body.\n") -> str:
    return "---\n" + json.dumps(meta, indent=1) + "\n---\n" + body


def meta(**fields: object) -> dict:
    base = {"version": 1, "id": "20261212-abcdef", "state": "proposed", "kind": "rule", "target": "skills/a/SKILL.md",
            "items": ["80", "93"], "changes": ["a" * 40, "b" * 40], "texts": [], "owner": "maintainer",
            "issue": None, "high": False, "links": [],
            "rule": {"rule": "x", "scope": "y", "verified_by": "z", "provenance": "80, 93"}, "feedback": None,
            "history": [{"date": NOW, "from": None, "to": "proposed", "by": "routine", "reason": None,
                         "items_at": 2}]}
    base.update(fields)
    return base


def commit_files(repo: Path, files: dict[str, str | None], message: str = "edit", ref: str = BRANCH) -> str:
    """Commit files onto ref through a temporary worktree (None deletes). Test-only: the store's own writer is
    proposals.py."""
    wt = repo.parent / f"wt-{os.getpid()}-{len(files)}"
    git(repo, "worktree", "add", "-q", str(wt), ref)
    try:
        for name, text in files.items():
            path = wt / name
            if text is None:
                git(wt, "rm", "-q", name)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            git(wt, "add", name)
        git(wt, "commit", "-qm", message)
        return git(wt, "rev-parse", "HEAD")
    finally:
        git(repo, "worktree", "remove", "--force", str(wt))
