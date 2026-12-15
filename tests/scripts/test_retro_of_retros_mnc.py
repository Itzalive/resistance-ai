"""#132 must-not-change criteria MNC1-MNC10: today's behaviour, pinned before any change (spec section 5)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SUMMARY = REPO / "skills" / "running-retrospectives" / "scripts" / "summary.py"
GATHER = REPO / "skills" / "running-retrospectives" / "scripts" / "gather.py"
CHECK = REPO / "skills" / "configure" / "scripts" / "check-defaults.py"
A = "a" * 40

PINNED = [
    # MNC1: pending alone runs no host command
    "tests/scripts/test_retrospective_pending_contract.py::test_pending_alone_runs_no_host_command",
    # MNC2: --max defaults to 5, --max 0 exits 2
    "tests/scripts/test_retrospective_changes.py::test_max_defaults_to_five",
    "tests/scripts/test_retrospective_changes.py::test_max_below_one_exits_2",
    # MNC5: gather with no scope, --item and --all as today
    "tests/scripts/test_retrospective_gather.py::test_all_runs_ignores_the_marker",
    "tests/scripts/test_retrospective_gather.py::test_the_latest_marker_wins_and_runs_are_split_by_line",
    # MNC6: a marker-only commit is not a change
    "tests/scripts/test_retrospective_changes.py::test_a_commit_adding_only_retrospective_markers_is_not_a_change",
    "tests/scripts/test_retrospective_changes.py::test_a_marker_commit_that_also_changes_code_is_a_change",
    "tests/scripts/test_retrospective_changes.py::test_a_marker_commit_that_also_adds_a_review_line_is_a_change",
    # MNC7: push retries once after a rejected push, never forces
    "tests/scripts/test_retrospective_changes.py::test_push_after_origin_moved_fetches_merges_and_pushes_once",
    # MNC8: running-retrospectives' pinned sentences
    "tests/scripts/test_retrospective_pending_contract.py",
    "tests/scripts/test_run_record_contract.py",
    "tests/scripts/test_retrospective_change_contract.py",
    "tests/scripts/test_log_ship_contract.py",
    # MNC10: the description budget and the skill map
    "tests/test_evals_layout.py::test_e8_description_budget",
    "tests/test_skill_map.py",
]


@pytest.mark.parametrize("node", PINNED)
def test_pinned_behaviour_still_holds(node: str) -> None:
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", node],
                            cwd=REPO, capture_output=True, text=True, timeout=600)
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]


def test_mnc3_summary_accepts_items_holding_all(tmp_path: Path) -> None:
    block = {"version": 1, "change": A, "items": ["all", "132"], "runs": 1, "friction": {}, "classes": {},
             "missed": [], "lens_gaps": []}
    report = (f"<!-- resistance-engine:retrospective change={A} -->\n# Retrospective\n\nNothing.\n\n"
              f"<!-- resistance-engine:retrospective-summary\n{json.dumps(block)}\n-->\n")
    path = tmp_path / "r.md"
    path.write_text(report, encoding="utf-8")
    result = subprocess.run([sys.executable, str(SUMMARY), str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["items"] == ["all", "132"]


def _git(cwd: Path, *args: str) -> str:
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com", "PATH": "/usr/bin:/bin", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_CONFIG_NOSYSTEM": "1", "HOME": str(cwd)}
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_mnc4_a_marker_and_a_build_run_count_one_run(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "init")
    _git(repo, "checkout", "-q", "-b", "b")
    marker = {"ts": "2026-01-02T00:00:00Z", "item_id": "all", "skill": "running-retrospectives", "triage": None,
              "reviews": {}, "findings": {}, "tokens": {}, "friction": [], "cutoff": {"runs": 0, "reviews": 0}}
    build = {"ts": "2026-01-02T00:00:01Z", "item_id": "132", "skill": "build",
             "triage": {"size": "small", "risk_class": "low"}, "reviews": {}, "findings": {}, "tokens": {},
             "friction": []}
    (repo / ".run_records.jsonl").write_text(json.dumps(marker) + "\n" + json.dumps(build) + "\n", encoding="utf-8")
    _git(repo, "add", ".run_records.jsonl")
    _git(repo, "commit", "-qm", "marker and a run")
    rev = _git(repo, "rev-parse", "HEAD")
    result = subprocess.run([sys.executable, str(GATHER), "--change", rev], cwd=repo, capture_output=True,
                            text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["counts"]["runs"] == 1


def test_mnc9_a_config_that_sets_no_new_key_is_still_valid(tmp_path: Path) -> None:
    path = tmp_path / "resistance-engine.json"
    # #170: `inline_max_tasks` was removed outright (the owner's choice), so it left this sample config.
    path.write_text(json.dumps({"run_logs": "main-checkout", "issue_tracker": "github"}), encoding="utf-8")
    result = subprocess.run([sys.executable, str(CHECK), str(path)], capture_output=True, text=True)
    assert result.returncode == 0 and result.stdout.strip() == "OK", result.stdout
