"""The skill map after step 6 of #47 (design §5, §6, §16): phases in the menu, stages hidden and triaging first.

Pins structure only: folders, frontmatter flags, description length and the loaded-skill names. Behaviour is
the eval suite's job.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / "skills"

PHASES = ("explore", "design", "build", "ship")
STAGES = ("specifying-epics", "planning-features", "specifying-features", "specifying-work-items",
          "writing-plans", "executing-plans", "survivability")
SHARED = ("triaging-work", "assessing-risk", "reviewing-code", "recording-runs")
# Kept until step 9 (#49) decides whether each is dropped; out of the menu meanwhile.
DROP_CANDIDATES = ("verification-before-completion", "dispatching-parallel-agents")
RUN_DIRECTLY = ("debugging", "defining-architecture", "writing-skills")
REMOVED = ("subagent-driven-development", "requesting-code-review", "receiving-code-review",
           "finishing-a-development-branch", "test-driven-development", "systematic-debugging",
           "using-git-worktrees")
STAGE_DESCRIPTION_LIMIT = 200


def _frontmatter(name: str) -> dict[str, str]:
    spec = importlib.util.spec_from_file_location(
        "check_skill", SKILLS / "writing-skills" / "scripts" / "check-skill.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.frontmatter((SKILLS / name / "SKILL.md").read_text(encoding="utf-8")) or {}


def test_every_skill_folder_is_mapped() -> None:
    mapped = set(PHASES + STAGES + SHARED + DROP_CANDIDATES + RUN_DIRECTLY + ("using-resistance-engine",))
    assert {p.name for p in SKILLS.iterdir() if p.is_dir()} == mapped


@pytest.mark.parametrize("name", REMOVED)
def test_merged_renamed_and_dropped_skills_are_gone(name: str) -> None:
    assert not (SKILLS / name).exists()


@pytest.mark.parametrize("name", PHASES + RUN_DIRECTLY)
def test_phases_and_run_directly_skills_are_in_the_menu_and_model_invocable(name: str) -> None:
    fields = _frontmatter(name)
    assert fields["name"] == name
    assert "user-invocable" not in fields
    assert "disable-model-invocation" not in fields


@pytest.mark.parametrize("name", STAGES + SHARED + DROP_CANDIDATES)
def test_stages_are_hidden_from_the_menu_with_short_descriptions(name: str) -> None:
    fields = _frontmatter(name)
    assert fields["name"] == name
    assert fields.get("user-invocable") == "false"
    assert "disable-model-invocation" not in fields
    assert len(fields["description"]) <= STAGE_DESCRIPTION_LIMIT
    assert "Loaded" in fields["description"], "a stage description names who loads it"


@pytest.mark.parametrize("name", PHASES)
def test_phase_descriptions_say_which_phase(name: str) -> None:
    assert _frontmatter(name)["description"].startswith(f"{name.capitalize()} phase.")


@pytest.mark.parametrize("name", PHASES + STAGES + ("defining-architecture",))
def test_phases_and_stages_triage_before_their_first_step(name: str) -> None:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    steps = re.search(r"^(## Steps|## The Process|## Checklist|1\. )", text, re.MULTILINE)
    triage = text.find("resistance-engine:triaging-work")
    assert triage != -1, "loads triaging-work when there is no triage record"
    assert "no triage record" in text
    assert steps is None or triage < steps.start() or name in PHASES, "triage comes before the first step"


@pytest.mark.parametrize("name", PHASES)
def test_phase_step_one_is_triage(name: str) -> None:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    steps = text.split("## Steps", 1)[1] if "## Steps" in text else text.split("## The Process", 1)[1]
    first = re.search(r"^(1\.|### Step 0)[^\n]*\n", steps, re.MULTILINE)
    assert first is not None
    assert "Triage" in first.group(0)


def test_no_skill_names_a_removed_skill_as_something_to_load() -> None:
    allowed = {SKILLS / "recording-runs" / "SKILL.md", SKILLS / "recording-runs" / "scripts" / "review-log.py"}
    for path in SKILLS.rglob("*"):
        if not path.is_file() or path in allowed or path.suffix not in {".md", ".py", ".sh", ".mjs"}:
            continue
        text = path.read_text(encoding="utf-8")
        for name in REMOVED:
            assert name not in text, f"{path.relative_to(REPO)} names {name}"


def test_review_log_still_accepts_the_old_names() -> None:
    text = (SKILLS / "recording-runs" / "scripts" / "review-log.py").read_text(encoding="utf-8")
    for name in ("subagent-driven-development", "requesting-code-review", "finishing-a-development-branch",
                 "executing-plans", "reviewing-code", "ship"):
        assert f'"{name}"' in text
