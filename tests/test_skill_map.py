"""The skill map after the phases (design §5, §6, §14, §15; #47 step 6).

Pins structure, not prose: which skills exist, which are in the `/` menu, how long the
descriptions Claude sees on every turn are, that every phase and stage triages first, and that
every `resistance-engine:<name>` a skill names exists.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / "skills"

PHASES = ("explore", "design", "build", "ship")
STAGES = ("specifying-epics", "planning-features", "specifying-features", "specifying-work-items",
          "writing-plans", "executing-plans", "survivability")
SHARED = ("triaging-work", "assessing-risk", "reviewing-code", "recording-runs")
RUN_DIRECTLY = ("debugging", "defining-architecture", "writing-skills", "running-retrospectives")
USER_ONLY = ("configure", "running-retro-of-retros")  # in the / menu only: a person decides to run it
ROUTER = "using-resistance-engine"
GONE = ("subagent-driven-development", "requesting-code-review", "receiving-code-review",
        "finishing-a-development-branch", "systematic-debugging", "test-driven-development",
        "using-git-worktrees", "verification-before-completion", "dispatching-parallel-agents")
AGENTS = {p.stem for p in (REPO / "agents").glob("*.md")}
OVERLAYS = {"SPEC_DESIGN.md": "specifying-work-items", "PLAN_WRITING.md": "writing-plans",
            "ARCHITECTURE_DESIGN.md": "defining-architecture", "RISK.md": "assessing-risk"}


def frontmatter(name: str) -> dict[str, str]:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, name
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if re.match(r"^[a-z-]+:", line):
            key, value = line.split(":", 1)
            fields[key] = value.strip()
    return fields


def description(name: str) -> str:
    raw = frontmatter(name)["description"]
    return raw[1:-1] if raw.startswith('"') else raw


def test_the_skill_folders_are_exactly_the_map() -> None:
    expected = set(PHASES + STAGES + SHARED + RUN_DIRECTLY + USER_ONLY + (ROUTER,))
    assert {p.name for p in SKILLS.iterdir() if p.is_dir()} == expected


@pytest.mark.parametrize("name", PHASES + RUN_DIRECTLY)
def test_phases_and_direct_skills_are_in_the_menu_and_the_skill_list(name: str) -> None:
    fields = frontmatter(name)
    assert "user-invocable" not in fields
    assert "disable-model-invocation" not in fields


@pytest.mark.parametrize("name", USER_ONLY)
def test_user_only_skills_are_out_of_the_skill_list(name: str) -> None:
    fields = frontmatter(name)
    assert fields.get("disable-model-invocation") == "true"
    assert "user-invocable" not in fields


@pytest.mark.parametrize("name", STAGES + SHARED)
def test_stages_and_shared_skills_are_model_only(name: str) -> None:
    fields = frontmatter(name)
    assert fields.get("user-invocable") == "false"
    assert "disable-model-invocation" not in fields, "a phase couldn't load it"


@pytest.mark.parametrize("name", STAGES + SHARED + PHASES + USER_ONLY)
def test_descriptions_are_short(name: str) -> None:
    assert len(description(name)) <= 200


@pytest.mark.parametrize("name", STAGES + SHARED)
def test_stage_descriptions_name_what_loads_them(name: str) -> None:
    assert "Loaded " in description(name)


TRIAGE_CHECK = re.compile(r"no triage record[^\n]{0,250}?load `resistance-engine:triaging-work`")


@pytest.mark.parametrize("name", PHASES + STAGES + ("reviewing-code",))
def test_every_phase_and_stage_triages_before_its_first_step(name: str) -> None:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]
    check = TRIAGE_CHECK.search(text)
    assert check, f"{name}: no 'if no triage record, load triaging-work' check"
    first_step = re.search(r"^(### Step 2|2\. |## Steady-State Preflight|## Quick Reference|## When to Use)", text, re.M)
    assert first_step is None or check.start() < first_step.start(), f"{name}: the triage check comes too late"


@pytest.mark.parametrize("name", sorted(p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()))
def test_descriptions_with_a_colon_are_quoted(name: str) -> None:
    raw = frontmatter(name)["description"]
    if ": " in raw or raw.startswith(("'", '"', "|", ">")):
        assert raw.startswith('"') and raw.endswith('"') or raw in ("|", ">"), (
            f"{name}: an unquoted description containing ': ' is invalid YAML")


def test_dropped_and_merged_skills_are_gone() -> None:
    for name in GONE:
        assert not (SKILLS / name).exists(), name


def _named_references() -> list[tuple[Path, str]]:
    found = []
    for root in (SKILLS, REPO / "agents", REPO / "hooks"):
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".json", ""} and "__pycache__" not in path.parts:
                text = path.read_text(encoding="utf-8", errors="ignore")
                # `<!-- resistance-engine:retrospective ...` is a report marker (#80), not a skill name
                found += [(path, n) for n in re.findall(r"(?<!<!-- )resistance-engine:([a-z][a-z-]*[a-z])", text)]
    return found


def test_every_named_skill_or_agent_exists() -> None:
    names = {p.name for p in SKILLS.iterdir() if p.is_dir()} | AGENTS
    missing = sorted({(str(path.relative_to(REPO)), n) for path, n in _named_references() if n not in names})
    assert missing == []


def test_old_names_survive_only_in_the_compatibility_notes() -> None:
    allowed = {SKILLS / "recording-runs" / "SKILL.md", SKILLS / "recording-runs" / "scripts" / "review-log.py",
               SKILLS / "configure" / "SKILL.md", SKILLS / "configure" / "scripts" / "find-old-names.py",
               SKILLS / "running-retrospectives" / "scripts" / "gather.py"}
    hits = []
    for path in SKILLS.rglob("*"):
        if path.is_file() and path not in allowed and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8", errors="ignore")
            hits += [(str(path.relative_to(REPO)), n) for n in GONE if n in text]
    assert hits == []


@pytest.mark.parametrize("overlay, skill", OVERLAYS.items())
def test_each_overlay_is_still_read_by_its_skill(overlay: str, skill: str) -> None:
    texts = [p.read_text(encoding="utf-8") for p in (SKILLS / skill).rglob("*.md")]
    assert any(overlay in text for text in texts)


def test_the_reference_scan_still_finds_skill_names() -> None:
    # A positive control: a scan that matches nothing would pass test_every_named_skill_or_agent_exists vacuously.
    names = {n for _, n in _named_references()}
    assert {"triaging-work", "recording-runs", "code-reviewer"} <= names
    assert "retrospective" not in names and "retrospective-summary" not in names
