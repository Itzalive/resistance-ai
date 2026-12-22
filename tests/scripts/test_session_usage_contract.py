"""The two cost standards fit cost from gather.py's per-item sums (#185, AC16)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"


@pytest.mark.parametrize(("skill", "heading"), [("planning-features", "Cost"), ("specifying-features", "Costing")])
def test_cost_is_fitted_from_gathers_per_item_sums(skill: str, heading: str, section_text: Callable[[str, str], str]) -> None:
    standards = SKILLS / skill / "references" / "standards.md"
    text = standards.read_text(encoding="utf-8")
    [fit] = [line for line in section_text(text, heading).splitlines() if "fit a fixed cost per plan" in line]
    script = re.search(r"`python <skills-dir>/(\S+) --item <id>`", fit).group(1)
    assert script == "running-retrospectives/scripts/gather.py" and (SKILLS / script).is_file()
    assert "`<skills-dir>` in the commands below is the plugin's `skills/` folder (two levels above this file)" in text
    assert "`usage.items`" in fit and "sums `usage` over both logs" in fit
    assert "a run record's own `usage` is only what came after the last review entry" in fit
    assert ".run_records.jsonl" not in fit
    assert "`guess`" in section_text(text, heading)
