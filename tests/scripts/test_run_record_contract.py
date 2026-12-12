"""Where run records are written and the retrospective starts (design §11, #6, #15, E12).

Pins structure: which skills write the record at their end, that ship writes it before the
options and starts the retrospective after, and the retrospective's frontmatter and script.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

SKILLS = Path("skills")
RECORD_STEP = re.compile(r"`resistance-engine:recording-runs`[^\n]*run record|run record[^\n]*`resistance-engine:recording-runs`")


def body(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]


def frontmatter(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[0]


@pytest.mark.parametrize("name", ["explore", "design", "build", "debugging", "writing-skills", "defining-architecture",
                                  "configure"])
def test_each_run_that_can_end_here_writes_its_record(name: str) -> None:
    assert RECORD_STEP.search(body(name)), f"{name}: no step that writes the run record with recording-runs"


@pytest.mark.parametrize("name", ["explore", "design", "build"])
def test_a_phase_that_hands_off_writes_no_record_of_its_own(name: str) -> None:
    assert "writes none" in body(name)


def test_ship_writes_run_record_before_presenting_options() -> None:
    text = body("ship")
    assert "### Step 1b: Write the Run Record" in text
    assert "review-log.py run-record" in text
    assert text.index("### Step 1b: Write the Run Record") < text.index("### Step 3: Present Options")


def test_ship_leaves_the_retrospective_to_the_pending_routine_after_integrating() -> None:
    """#93 D14: Step 5 runs no retrospective; `pending` covers the change once it is finished."""
    text = body("ship")
    step5 = text.split("### Step 5: Retrospective", 1)[1].split("### Step 6", 1)[0]
    assert text.index("### Step 4: Execute Choice") < text.index("### Step 5: Retrospective")
    assert "`running-retrospectives pending` covers the change" in step5
    assert "resistance-engine:running-retrospectives" not in step5


def test_the_retrospective_runs_in_a_fork_and_waits_for_its_result() -> None:
    fields = frontmatter("running-retrospectives")
    assert re.search(r"^context: fork$", fields, re.M)
    assert re.search(r"^background: false$", fields, re.M)
    assert "user-invocable" not in fields and "disable-model-invocation" not in fields


def test_the_retrospective_reads_through_its_script_and_applies_nothing() -> None:
    fields = frontmatter("running-retrospectives")
    text = body("running-retrospectives")
    assert 'scripts/gather.py' in fields and "scripts/gather.py" in text
    assert "never applies" in text.lower() or "never apply" in text.lower()
    for kind in ("environmental", "logical", "ambiguity", "procedural"):
        assert kind in text


def test_ship_names_the_pending_routine_before_the_worktree_is_removed() -> None:
    text = body("ship")
    pending = text.index("`running-retrospectives pending` covers the change")
    assert text.index("### Step 4: Execute Choice") < pending < text.index("worktree remove <worktree-path>")


def test_ship_writes_a_record_when_it_stops_before_step_1b() -> None:
    text = body("ship")
    stop = text.index("If the run stops before Step 1b")
    assert stop < text.index("### Step 1: Verify Tests")
    assert RECORD_STEP.search(text[stop:text.index("### Step 1: Verify Tests")])


def test_ship_counts_only_this_runs_reviews_as_the_highest_round() -> None:
    step = body("ship").split("### Step 1b", 1)[1].split("### Step 1c", 1)[0]
    assert "after its last run record" in step and "highest round" in step


def test_every_option_goes_on_to_the_retrospective() -> None:
    options = body("ship").split("### Step 4: Execute Choice", 1)[1].split("### Step 5", 1)[0]
    assert options.count("Retrospective (Step 5)") == 3
    option4 = options.split("#### Option 4: Discard", 1)[1]
    assert "Then: cleanup (Step 6)" in option4 and "Retrospective (Step 5)" not in option4


def test_configure_records_its_run_after_the_commit_and_before_the_report() -> None:
    step = body("configure").split("7. **Commit, record and report.**", 1)[1]
    assert step.index("Commit the proposal") < step.index("`resistance-engine:recording-runs`") < step.index(
        "Then tell the owner")
    assert "`skill` `configure`" in step and "`triage` null when nothing was proposed" in step
    assert '"risk_class": "high"' in step and "not friction" in step
    assert "the proposal's files only (not the two logs)" in step
    branch = body("configure").split("1. **Branch.**", 1)[1].split("\n2. ", 1)[0]
    assert "`.review_log.jsonl` and `.run_records.jsonl` alone don't count" in branch  # a re-run isn't stopped


def test_the_marker_carries_the_gathers_cutoff() -> None:
    text = body("running-retrospectives")
    start = text.index("7. **Mark a retrospective across items.**")
    end = text.find("\n\n", start)
    step7 = text[start:end if end != -1 else len(text)]
    assert "`cutoff`" in step7 and "marker" in step7.lower()
    assert "do not run" in step7.lower()  # the cut-off comes from the gather you analysed
    assert "default branch" in step7 and "conflict" in step7  # a line count holds only if earlier lines stay put
    step1 = text[text.index("1. **Gather.**"):text.index("2. **Read the friction notes")]
    assert "`cutoff`" in step1
