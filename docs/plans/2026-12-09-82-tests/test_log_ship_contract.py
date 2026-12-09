"""The ship and step 7 text and the attributes #82 pins (spec AC12, AC21; plan 2, Task 4)."""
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
