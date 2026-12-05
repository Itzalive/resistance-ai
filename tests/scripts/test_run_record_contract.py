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


# configure is left out until its own PR: it is a High path in RISK.md.
@pytest.mark.parametrize("name", ["explore", "design", "build", "debugging", "writing-skills", "defining-architecture"])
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


def test_ship_starts_the_retrospective_for_the_item_after_integrating() -> None:
    text = body("ship")
    start = text.index("resistance-engine:running-retrospectives")
    assert start > text.index("### Step 4: Execute Choice")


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
