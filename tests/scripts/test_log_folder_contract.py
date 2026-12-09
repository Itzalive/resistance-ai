"""The skill text and attributes #82 pins (spec AC12, AC19; plan 2, Task 3)."""
from __future__ import annotations

import json
import re
from pathlib import Path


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


def test_recording_runs_leaves_git_states_to_the_agent() -> None:
    # D12: R11's only mitigation is this sentence.
    assert "finish or abort such an operation" in RECORDING


def test_recording_runs_names_the_cost_of_main_checkout() -> None:
    assert "cost of `main-checkout`" in RECORDING


def test_recording_runs_commits_after_a_run_record_and_never_pushes() -> None:
    run_record = section(RECORDING, "## Run record (one per run)")
    after_block = run_record.split("run-record --from", 1)[1]
    assert "review-log.py\" commit" in after_block or "review-log.py commit" in after_block
    assert "never pushes" in RECORDING
    assert "start a branch's runs on that branch" in RECORDING


def test_the_hook_section_and_docstring_state_the_log_folder_rule() -> None:
    hook_section = RECORDING[RECORDING.index("The plugin's `PreToolUse` hook"):]
    assert "log folder" in hook_section.split("\n\n", 1)[0]
    assert "the worktree's own log, #82" not in RECORDING
    docstring = HOOK.split('"""', 2)[1]
    assert "log folder" in docstring and "at the root of the checkout it\nruns in" not in docstring
