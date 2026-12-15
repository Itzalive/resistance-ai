from __future__ import annotations

from pathlib import Path


def test_executing_plans_runs_review_then_survivability_then_ship() -> None:
    skill_text = Path("skills/executing-plans/SKILL.md").read_text(encoding="utf-8")
    plan_end = skill_text.split("## Plan end", 1)[1]

    review = plan_end.index("resistance-engine:reviewing-code")
    survivability = plan_end.index("Use resistance-engine:survivability")
    ship = plan_end.index("Use resistance-engine:ship")
    assert review < survivability < ship


def test_subagent_path_leaves_plan_end_to_the_skill() -> None:
    # #144 dropped the process diagram; the one plan-end order is SKILL.md's, pinned above.
    text = Path("skills/executing-plans/references/subagents.md").read_text(encoding="utf-8")

    assert "plan end are in SKILL.md" in text
    assert "resistance-engine:survivability" not in text and "resistance-engine:ship" not in text
