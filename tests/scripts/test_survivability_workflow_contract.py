from __future__ import annotations

from pathlib import Path


def test_executing_plans_runs_review_then_survivability_then_ship() -> None:
    skill_text = Path("skills/executing-plans/SKILL.md").read_text(encoding="utf-8")
    plan_end = skill_text.split("## Plan end", 1)[1]

    review = plan_end.index("resistance-engine:reviewing-code")
    survivability = plan_end.index("Use resistance-engine:survivability")
    ship = plan_end.index("Use resistance-engine:ship")
    assert review < survivability < ship


def test_subagent_process_diagram_runs_survivability_before_ship() -> None:
    text = Path("skills/executing-plans/references/subagents.md").read_text(encoding="utf-8")

    assert '"Use resistance-engine:reviewing-code" -> "Use resistance-engine:survivability";' in text
    assert '"Use resistance-engine:survivability" -> "Use resistance-engine:ship";' in text
