"""The owner's approval of a finished High fix, logged with its commit (#199 D6)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from log_support import git, init, isolated  # noqa: F401 (isolated is autouse)
from test_review_log_cli import append_args, read_log, run
from test_review_log_tally import ITEM, entry, tally
from test_session_usage import Transcripts, transcripts  # noqa: F401 (transcripts is a fixture)

GATHER = Path("skills/running-retrospectives/scripts/gather.py").resolve()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    init(tmp_path)
    (tmp_path / "a.txt").write_text("a\n", encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "fix")
    return tmp_path


def head(repo: Path) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def approval(commit: str | None, **overrides: str | None) -> list[str]:
    return append_args(**{"--skill": "ship", "--phase": "OWNER_APPROVAL", "--reviewer-model": "owner",
                          "--independence": "owner", "--risk-class": "high", "--approved-commit": commit,
                          "--reason": "Sam, 2026-12-27: approved, merge it", **overrides})


@pytest.mark.parametrize("verdict", ["APPROVED", "REJECTED"])
def test_an_answer_is_logged_with_the_full_commit(repo: Path, verdict: str) -> None:
    result = run(repo, *approval(head(repo)[:9], **{"--verdict": verdict}))
    assert result.returncode == 0, result.stderr
    logged = read_log(repo)[-1]
    assert logged["approved_commit"] == head(repo)
    assert logged["verdict"] == verdict and logged["findings"] == []
    assert logged["reason"] == "Sam, 2026-12-27: approved, merge it"


@pytest.mark.parametrize("overrides, names", [
    ({"--approved-commit": None}, "--approved-commit"),
    ({"--approved-commit": "deadbeef"}, "deadbeef"),
    ({"--approved-commit": "--all"}, "--all"),
    ({"--approved-commit": "HEAD"}, "HEAD"),
    ({"--risk-class": "medium"}, "--risk-class high"),
    ({"--risk-class": None}, "--risk-class high"),
    ({"--reason": None}, "--reason"),
    ({"--reason": "  "}, "--reason"),
    ({"--verdict": "PASS"}, "APPROVED"),
    ({"--reviewer-model": "opus"}, "owner"),
    ({"--independence": "self"}, "owner"),
], ids=["no commit", "unknown commit", "an option", "a moving name", "medium", "no class", "no words", "blank words", "a gate's verdict",
        "a model", "self"])
def test_an_incomplete_approval_is_refused(repo: Path, overrides: dict[str, str | None], names: str) -> None:
    args = approval(head(repo), **overrides)
    if overrides.get("--approved-commit") == "--all":
        at = args.index("--approved-commit")
        args[at:at + 2] = ["--approved-commit=--all"]
    result = run(repo, *args)
    assert result.returncode == 2, result.stdout
    assert names in result.stderr
    assert not (repo / ".review_log.jsonl").exists()


@pytest.mark.parametrize("overrides", [
    {"--independence": "owner"}, {"--reviewer-model": "owner"}, {"--reviewer-model": "Owner"}, {"--approved-commit": "HEAD"}])
def test_no_review_passes_itself_off_as_the_owner(repo: Path, overrides: dict[str, str]) -> None:
    result = run(repo, *append_args(**overrides))
    assert result.returncode == 2
    assert "OWNER_APPROVAL" in result.stderr


def test_a_finding_on_an_approval_is_refused(repo: Path) -> None:
    result = run(repo, *approval(head(repo)), "--finding", "minor:wording:x")
    assert result.returncode == 2 and "--reason" in result.stderr


def test_a_run_record_does_not_count_it_as_a_review(repo: Path) -> None:
    record = {"item_id": "x", "skill": "ship", "triage": None, "reviews": {"OWNER_APPROVAL": 1}, "findings": {},
              "tokens": {}, "friction": []}
    assert run(repo, "run-record", "--from", "-", stdin=json.dumps(record)).returncode == 2


@pytest.mark.parametrize("known", [True, False], ids=["with usage", "without usage"])
def test_tally_skips_it(tmp_path: Path, transcripts: Transcripts, known: bool) -> None:  # noqa: F811
    review = entry(1, "CODE_REVIEW")
    answer = entry(2, "OWNER_APPROVAL") if known else entry(2, "OWNER_APPROVAL", session=None)
    counted, _ = tally(tmp_path, [review, answer])
    assert counted == tally(tmp_path, [review])[0]
    assert ITEM not in counted.get("no_usage", [])


def test_the_retrospective_does_not_count_it_as_a_review() -> None:
    spec = importlib.util.spec_from_file_location("gather", GATHER)
    gather = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gather)
    review = entry(1, "CODE_REVIEW")
    rejected = {**entry(2, "OWNER_APPROVAL"), "verdict": "REJECTED"}
    assert gather.count_reviews([review, rejected]) == gather.count_reviews([review])
