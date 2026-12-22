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
    script = "running-retrospectives/scripts/gather.py"
    assert re.findall(r"`python <skills-dir>/(\S+) --all`", fit) == [script] and (SKILLS / script).is_file()
    assert "`<skills-dir>` in the commands below is the plugin's `skills/` folder (two levels above this file)" in text
    assert "`usage.items`" in fit and "sums `usage` over both logs" in fit
    assert "a run record's own `usage` is only what came after the last review entry" in fit
    assert "for each count and model on its own" in fit  # one sum would be mostly cache reads
    assert "From these, fit a fixed cost per plan" in fit and "from the project's `.run_records.jsonl`" not in fit
    assert ("whose `no_usage` and `malformed` are 0, whose `tokens` aren't empty, and that `usage.overlaps` doesn't list"
            in fit)  # a part isn't the cost
    assert "no such item in `usage.items`" in section_text(text, heading)  # unknown tokens are a guess, not a cost of zero


def test_the_retrospective_says_what_usage_sums_and_leaves_out() -> None:
    text = (SKILLS / "running-retrospectives" / "SKILL.md").read_text(encoding="utf-8")
    assert "`usage` sums tokens by model: per item, per review phase" in text
    assert "Lines it lists under `overlaps`, or counts under `no_usage` or `malformed`, are in no sum" in text
    assert "it also prints its records, without each line's `usage`" in text
