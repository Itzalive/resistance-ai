"""The skill text and attributes #82 pins (spec AC12, AC19, AC21; plan 2, Task 3)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
RECORDING = (SKILLS / "recording-runs" / "SKILL.md").read_text(encoding="utf-8")
SHIP = (SKILLS / "ship" / "SKILL.md").read_text(encoding="utf-8")
RETRO = (SKILLS / "running-retrospectives" / "SKILL.md").read_text(encoding="utf-8")
CONFIGURE = (SKILLS / "configure" / "SKILL.md").read_text(encoding="utf-8")
HOOK = (SKILLS / "recording-runs" / "scripts" / "pr-gate-check.py").read_text(encoding="utf-8")
SCHEMA = json.loads((SKILLS / "configure" / "schema.json").read_text(encoding="utf-8"))


def section(text: str, heading: str) -> str:
    start = text.index(heading)
    level = len(heading) - len(heading.lstrip("#"))
    rest = text[start + len(heading):]
    end = re.search(rf"^#{{1,{level}}} ", rest, re.M)
    return rest[: end.start()] if end else rest


def step(text: str, number: int) -> str:
    match = re.search(rf"^{number}\. .*?(?=^\d+\. |\Z|^#)", text, re.M | re.S)
    assert match, number
    return match.group(0)


# --- AC19: the second reader ---------------------------------------------------------------------

def test_running_retrospectives_reads_run_logs() -> None:
    said = SCHEMA["keys"]["run_logs"]["description"].split("Read by", 1)[1]
    assert "running-retrospectives" in said
    assert "`run_logs`" in RETRO and "resistance-engine.json" in RETRO


# --- AC12: recording-runs ---------------------------------------------------------------------------

def test_recording_runs_says_where_the_logs_live() -> None:
    opening = RECORDING.split("## Rules", 1)[0]
    assert "log folder" in opening and "at the repository root" not in opening
    assert "Run it from the repository root" not in RECORDING
    assert "`run_logs`" in RECORDING and "`main-checkout`" in RECORDING
    assert "resistance-engine.json" in RECORDING


def test_recording_runs_names_the_cost_of_main_checkout() -> None:
    assert "cost of `main-checkout`" in RECORDING


def test_recording_runs_commits_after_a_run_record_and_never_pushes() -> None:
    assert "review-log.py\" commit" in RECORDING or "review-log.py commit" in RECORDING
    assert "never pushes" in RECORDING
    assert "start a branch's runs on that branch" in RECORDING


def test_the_hook_section_and_docstring_state_the_log_folder_rule() -> None:
    hook_section = RECORDING[RECORDING.index("The plugin's `PreToolUse` hook"):]
    assert "log folder" in hook_section.split("\n\n", 1)[0]
    assert "the worktree's own log, #82" not in RECORDING
    docstring = HOOK.split('"""', 2)[1]
    assert "log folder" in docstring and "at the root of the checkout it\nruns in" not in docstring


# --- AC12, AC21: ship and running-retrospectives ----------------------------------------------------

def test_ship_commits_the_logs_after_the_run_record() -> None:
    assert "review-log.py commit" in section(SHIP, "### Step 1b: Write the Run Record")


def test_ship_step_5_no_longer_says_the_logs_go_with_the_worktree() -> None:
    assert "go\nwith it" not in section(SHIP, "### Step 5: Retrospective")
    assert "go with it" not in section(SHIP, "### Step 5: Retrospective")


@pytest.mark.parametrize("text", [section(SHIP, "#### Option 1: Merge Locally"), step(RETRO, 7)],
                         ids=["ship option 1", "retrospectives step 7"])
def test_a_refused_merge_over_the_logs_stops_and_discards_nothing(text: str) -> None:
    assert "refuse" in text
    assert "commit them on the default branch" in text and "append their lines after" in text
    for command in ("git checkout -- ", "git stash drop", "git clean"):
        assert command in text, command
    assert "never" in text.lower()


def test_retrospectives_step_7_commits_the_marker_on_a_fresh_branch() -> None:
    text = step(RETRO, 7)
    assert "fresh branch" in text and "review-log.py commit" in text and "union" in text
    assert "keep the lines already on the default branch first" not in text


# --- AC12: this repository's attributes -------------------------------------------------------------

def test_this_repository_merges_both_logs_by_union() -> None:
    lines = (REPO / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert ".review_log.jsonl merge=union" in lines and ".run_records.jsonl merge=union" in lines
