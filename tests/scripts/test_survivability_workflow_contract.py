from __future__ import annotations

from pathlib import Path


def test_executing_plans_runs_survivability_before_ship() -> None:
    for path in ("skills/executing-plans/SKILL.md", "skills/executing-plans/references/inline.md"):
        skill_text = Path(path).read_text(encoding="utf-8")
        assert "Use resistance-engine:survivability" in skill_text, path
        assert skill_text.index("Use resistance-engine:survivability") < skill_text.index(
            "resistance-engine:ship"
        ), path


def test_executing_plans_flow_ends_in_ship() -> None:
    skill_text = Path("skills/executing-plans/SKILL.md").read_text(encoding="utf-8")
    assert '"Use resistance-engine:survivability" -> "Use resistance-engine:ship";' in skill_text
