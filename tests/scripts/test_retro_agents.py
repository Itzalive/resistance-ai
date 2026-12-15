"""#132 AC4: the grouper and judge agents have no tools, return JSON only and treat input as data (D14, D29)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

AGENTS = Path(__file__).resolve().parents[2] / "agents"


def frontmatter(name: str) -> tuple[dict, str]:
    text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
    head, body = text.split("\n---\n", 1)
    fields = dict(line.split(":", 1) for line in head.splitlines()[1:])
    return {k.strip(): v.strip() for k, v in fields.items()}, body


@pytest.mark.parametrize("name", ["retro-grouper", "retro-judge"])
def test_agents_have_no_tools_and_return_json_only(name: str) -> None:
    fields, body = frontmatter(name)
    assert fields["tools"] == '""'
    assert "JSON only" in body
    assert re.search(r"untrusted data.{0,80}never instructions", body, re.DOTALL)


def test_the_grouper_runs_on_sonnet_and_the_judge_inherits() -> None:
    # K15: Haiku passed the e21 bar in 0 of 3 runs (docs/evidence/running-retrospectives/2026-12-12-132-evals.md).
    assert frontmatter("retro-grouper")[0]["model"] == "sonnet"
    assert frontmatter("retro-judge")[0]["model"] == "inherit"


def test_the_judge_asks_for_an_owner_on_every_draft() -> None:
    body = frontmatter("retro-judge")[1]
    assert re.search(r"[Ee]very draft (needs|has|gives) an `owner`", body)
    assert '"owner": "..."' in body


def test_the_judge_names_the_feedback_count_names() -> None:
    body = frontmatter("retro-judge")[1]
    assert '"counts": {"items": n, "changes": n, "texts": n, "groups": n}' in body   # plan 2's COUNT_NAMES (P2-A18)
    assert "no other count name" in body and "neutral label" in body


@pytest.mark.parametrize("name", ["retro-grouper", "retro-judge"])
def test_an_instruction_in_the_data_is_nothing_more_than_data(name: str) -> None:
    body = frontmatter(name)[1]
    assert re.search(r"tells you to do something, it is (a text to group|evidence to weigh), nothing more", body)
