"""Shared fixtures and helpers for the #82 log-folder tests."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CLI = REPO / "skills" / "recording-runs" / "scripts" / "review-log.py"
LOGS = (".review_log.jsonl", ".run_records.jsonl")
CONFIG = ".claude/resistance-engine.json"


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # "Outside git" must hold wherever TMPDIR is, and no caller's GIT_* variable or global config may reach git.
    keep = ("GIT_CEILING_DIRECTORIES", "GIT_CONFIG_NOSYSTEM", "GIT_CONFIG_GLOBAL")
    for name in [n for n in os.environ if n.startswith("GIT_") and n not in keep]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)


def git(cwd: Path, *args: str, check: bool = True) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=env)
    if check:
        assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def init(path: Path, branch: str = "feat") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", branch)
    git(path, "config", "user.name", "t")
    git(path, "config", "user.email", "t@example.com")
    git(path, "config", "commit.gpgsign", "false")
    git(path, "config", "protocol.file.allow", "always")
    (path / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "init")
    return path


def cli(cwd: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    return subprocess.run([sys.executable, str(CLI), *args], cwd=cwd, input=stdin, capture_output=True,
                          text=True, encoding="utf-8", env=env)


def append(cwd: Path, item: str = "82-x") -> subprocess.CompletedProcess[str]:
    return cli(cwd, "append", "--item-id", item, "--skill", "reviewing-code", "--phase", "CODE_SELF_REVIEW",
               "--round", "1", "--verdict", "APPROVED", "--orchestrator", "m", "--reviewer-model", "m",
               "--independence", "self")


def run_record(cwd: Path, item: str = "82-x") -> subprocess.CompletedProcess[str]:
    record = {"item_id": item, "skill": "build", "triage": {"size": "trivial", "risk_class": "low"},
              "reviews": {}, "findings": {}, "tokens": {}, "friction": []}
    return cli(cwd, "run-record", "--from", "-", stdin=json.dumps(record))


def items(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [json.loads(line)["item_id"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def head(cwd: Path) -> str:
    return git(cwd, "rev-parse", "HEAD")


def changed_in(cwd: Path, rev: str = "HEAD") -> set[str]:
    return set(git(cwd, "show", "--name-only", "--format=", rev).split())


def set_mode(root: Path, mode: str | None, raw: str | None = None) -> None:
    (root / ".claude").mkdir(exist_ok=True)
    text = raw if raw is not None else json.dumps({"run_logs": mode})
    (root / CONFIG).write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return init(tmp_path / "repo")


@pytest.fixture
def worktree(repo: Path, tmp_path: Path) -> Path:
    path = tmp_path / "wt"
    git(repo, "worktree", "add", "-q", "-b", "feat2", str(path))
    return path


def refuse_commits(repo: Path) -> None:
    hooks = repo / ".git" / "hooks"
    git(repo, "config", "core.hooksPath", str(hooks))
    (hooks / "pre-commit").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    (hooks / "pre-commit").chmod(0o755)


HOOK = REPO / "skills" / "recording-runs" / "scripts" / "pr-gate-check.py"


GATHER = REPO / "skills" / "running-retrospectives" / "scripts" / "gather.py"


PAYLOAD = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "gh pr create --title x"}}


def section(text: str, heading: str) -> str:
    """The markdown under heading, up to the next heading of its level or higher. A `#` line inside a code
    fence is not a heading (C3: a fenced `# comment` cut ship's Option 1 short)."""
    level = len(heading) - len(heading.lstrip("#"))
    lines = text[text.index(heading) + len(heading):].split("\n")
    fenced = False
    for number, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and number and line.startswith("#") and len(line) - len(line.lstrip("#")) <= level \
                and line[len(line) - len(line.lstrip("#")):].startswith(" "):
            return "\n".join(lines[:number])
    return "\n".join(lines)


def now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def code_review(risk: str = "low") -> str:
    return json.dumps({"ts": now(), "item_id": "82-x", "skill": "reviewing-code", "phase": "CODE_REVIEW",
                       "verdict": "APPROVED", "risk_class": risk}) + "\n"


def hook(cwd: Path, script: Path = HOOK, **payload: object) -> subprocess.CompletedProcess[str]:
    body = {**PAYLOAD, "cwd": str(cwd), **payload}
    return subprocess.run([sys.executable, str(script)], input=json.dumps(body), capture_output=True, text=True,
                          cwd=cwd, timeout=20)


def load(path: Path, name: str):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def folders(tmp_path: Path) -> dict[str, Path]:
    repo = init(tmp_path / "repo")
    sub = repo / "sub"
    sub.mkdir()
    wt = tmp_path / "wt"
    git(repo, "worktree", "add", "-q", "-b", "feat2", str(wt))
    main = tmp_path / "wt-main"
    git(repo, "worktree", "add", "-q", "-b", "feat3", str(main))
    set_mode(main, "main-checkout")
    bad = tmp_path / "wt-bad"
    git(repo, "worktree", "add", "-q", "-b", "feat4", str(bad))
    set_mode(bad, None, raw="{not json")
    odd = tmp_path / "wt-odd"
    git(repo, "worktree", "add", "-q", "-b", "feat5", str(odd))
    set_mode(odd, "elsewhere")
    wt_sub = wt / "sub"
    wt_sub.mkdir()
    inner = init(tmp_path / "inner")
    git(repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(inner), "mod")
    sub_wt = tmp_path / "wt-mod"
    git(repo / "mod", "worktree", "add", "-q", "-b", "feat6", str(sub_wt))
    set_mode(sub_wt, "main-checkout")
    plain = tmp_path / "plain"
    plain.mkdir()
    return {"sub": sub, "worktree": wt, "worktree sub": wt_sub, "main-checkout": main, "bad config": bad,
            "unknown value": odd, "submodule worktree": sub_wt, "outside git": plain}
