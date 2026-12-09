"""What #82 must not change (spec §5, MNC1–MNC4): written against today's seams, before any change."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CLI = REPO / "skills" / "recording-runs" / "scripts" / "review-log.py"
HOOK = REPO / "skills" / "recording-runs" / "scripts" / "pr-gate-check.py"
GATHER = REPO / "skills" / "running-retrospectives" / "scripts" / "gather.py"
ENTRY = ("append", "--item-id", "82-mnc", "--skill", "reviewing-code", "--phase", "CODE_SELF_REVIEW", "--round", "1",
         "--verdict", "APPROVED", "--orchestrator", "m", "--reviewer-model", "m", "--independence", "self")


@pytest.fixture(autouse=True)
def _isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for name in [n for n in os.environ if n.startswith("GIT_") and n not in (
            "GIT_CEILING_DIRECTORIES", "GIT_CONFIG_NOSYSTEM", "GIT_CONFIG_GLOBAL")]:
        monkeypatch.delenv(name)
    for name in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{name}_NAME", "t")
        monkeypatch.setenv(f"GIT_{name}_EMAIL", "t@example.com")


def run(script: Path, cwd: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(script), *args], cwd=cwd, input=stdin, capture_output=True,
                          text=True, encoding="utf-8")


def test_mnc1_outside_git_append_writes_in_the_cwd(tmp_path: Path) -> None:
    result = run(CLI, tmp_path, *ENTRY)
    assert result.returncode == 0, result.stderr
    (line,) = (tmp_path / ".review_log.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(line)["item_id"] == "82-mnc"


def test_mnc2_the_hook_warns_without_a_review(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", "-b", "feat", str(tmp_path)], check=True)
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-qm", "x"], check=True)
    (tmp_path / ".review_log.jsonl").write_text("", encoding="utf-8")
    payload = {"hook_event_name": "PreToolUse", "cwd": str(tmp_path), "tool_name": "Bash",
               "tool_input": {"command": "gh pr create --title x"}}
    result = run(HOOK, tmp_path, stdin=json.dumps(payload))
    assert result.returncode == 0
    assert "has no `CODE_REVIEW` entry" in json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]


@pytest.mark.parametrize("raw", ["{not json", json.dumps({"hook_event_name": "PreToolUse", "cwd": 7,
                                                           "tool_name": "Bash",
                                                           "tool_input": {"command": "gh pr create"}})])
def test_mnc2_the_hook_fails_open(tmp_path: Path, raw: str) -> None:
    result = run(HOOK, tmp_path, stdin=raw)
    assert result.returncode == 0
    assert result.stdout == ""


def test_mnc3_an_explicit_log_is_relative_to_the_cwd(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    assert run(CLI, tmp_path / "sub", *ENTRY, "--log", "here.jsonl").returncode == 0
    assert (tmp_path / "sub" / "here.jsonl").is_file()
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_mnc3_gather_reads_explicit_paths_relative_to_the_cwd(tmp_path: Path) -> None:
    record = {"ts": "2026-01-01T00:00:00Z", "item_id": "82-mnc", "skill": "build",
              "triage": {"size": "small", "risk_class": "low"}, "reviews": {}, "findings": {}, "tokens": {},
              "friction": []}
    (tmp_path / "r.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
    (tmp_path / "l.jsonl").write_text("", encoding="utf-8")
    result = run(GATHER, tmp_path, "--item", "82-mnc", "--runs", "r.jsonl", "--log", "l.jsonl")
    assert result.returncode == 0, result.stderr
    assert [run["item_id"] for run in json.loads(result.stdout)["runs"]] == ["82-mnc"]


@pytest.mark.parametrize("command", [("append", "--item-id", "x"), ("run-record", "--from", "-")])
def test_mnc4_an_invalid_entry_exits_2_and_writes_nothing(tmp_path: Path, command: tuple[str, ...]) -> None:
    result = run(CLI, tmp_path, *command, stdin="{}")
    assert result.returncode == 2
    assert list(tmp_path.iterdir()) == []
