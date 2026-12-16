"""Review contexts (design §5 plugin agents, §7, §10; #47 step 7, #62).

Pins structure, not prose: the reviewer agents exist and are read-only, each review workflow
self-reviews in a fork and audits with the `auditor` agent at the class's model, and every
independent review logs its risk class.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
AGENTS = REPO / "agents"
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}

REVIEW_WORKFLOWS = ("specifying-work-items", "specifying-epics", "defining-architecture",
                    "planning-features", "specifying-features")


def agent_fields(name: str) -> dict[str, str]:
    text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, name
    return dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)


def field(name: str, key: str) -> str:
    return agent_fields(name).get(key, "").strip()


def text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["auditor", "risk-assessor"])
def test_reviewer_agents_are_read_only(name: str) -> None:
    tools = {t.strip() for t in field(name, "tools").split(",") if t.strip()}
    assert tools, f"{name} must list its tools"
    assert not tools & WRITE_TOOLS


@pytest.mark.parametrize("name", ["auditor", "risk-assessor"])
def test_audit_agents_take_their_model_from_the_call(name: str) -> None:
    assert field(name, "model") == "inherit"


def test_code_review_runs_on_opus() -> None:
    assert field("code-reviewer", "model") == "opus"
    assert "`model: opus`" in text("skills/reviewing-code/SKILL.md")


def test_old_prompt_files_are_folded_into_agents() -> None:
    assert not (REPO / "skills/specifying-work-items/spec-document-reviewer-prompt.md").exists()
    assert not (REPO / "skills/assessing-risk/assessor-prompt.md").exists()


# Split into the fork's half and the auditor's half (§9, step 10 B1, B2 and B3), each checked on its own,
# with the SKILL.md step that loads them in order.
SPLIT_REVIEW_STEP = {"specifying-work-items": "11", "specifying-epics": "8", "planning-features": "6",
                     "specifying-features": "6", "defining-architecture": "7"}


@pytest.mark.parametrize("skill", REVIEW_WORKFLOWS)
def test_each_workflow_self_reviews_in_a_fork_then_dispatches_the_auditor(skill: str) -> None:
    if skill in SPLIT_REVIEW_STEP:
        self_review = text(f"skills/{skill}/references/self-review.md")
        audit = text(f"skills/{skill}/references/audit.md")
        assert not (REPO / f"skills/{skill}/review-workflow.md").exists()
        assert "subagent_type: fork" in self_review and "resistance-engine:auditor" not in self_review
        assert "--independence self" in self_review and "reviewing-code" not in self_review
        assert "resistance-engine:auditor" in audit and "once the self-review passes" in audit
        assert "`opus`" in audit
        if skill in ("specifying-epics", "defining-architecture", "planning-features", "specifying-features"):
            assert "`sonnet`" in audit  # Medium epic, architecture, feature-map and feature audits stay on Sonnet (#119 A4, AC3)
        else:
            # #162 D11: the Sonnet auditor is a trial beside Opus, in its own block; nowhere else names Sonnet.
            assert "**Trial: an Opus and Sonnet pair (#162).**" in audit
            outside = audit.split("**Trial: an Opus and Sonnet pair (#162).**")[0] + audit.split("## Auditing an amendment")[1]
            assert "`sonnet`" not in outside.replace("reviewer_models.medium: sonnet", "")  # #119
        assert "--risk-class" in audit and "--independence fresh-context" in audit
        assert "reviewing-code" not in audit  # audits are not code reviews
        step = text(f"skills/{skill}/SKILL.md").split(f"\n{SPLIT_REVIEW_STEP[skill]}. ", 1)[1].split("\n## ", 1)[0]
        assert step.index("references/self-review.md") < step.index("references/audit.md")
        return
    workflow = text(f"skills/{skill}/review-workflow.md")
    fork = workflow.index("subagent_type: fork")
    audit = workflow.index("resistance-engine:auditor")
    assert fork < audit
    assert "`sonnet`" in workflow and "`opus`" in workflow
    assert "--risk-class" in workflow
    assert "reviewing-code" not in workflow  # audits are not code reviews


def test_plan_reviews_use_the_agents() -> None:
    plans = text("skills/writing-plans/SKILL.md")
    assert "resistance-engine:risk-assessor" in plans
    # #144 point 7: the alignment auditor is gone; the one-pass self-review still runs in a fork.
    assert not (REPO / "skills/writing-plans/references/alignment.md").exists()
    assert "subagent_type: fork" in text("skills/writing-plans/references/self-review.md")


def test_triage_names_the_model_for_each_class() -> None:
    triage = text("skills/triaging-work/SKILL.md")
    section = triage.split("## Reviewer models", 1)[1].split("\n## ", 1)[0]
    for row in ("| Spec audit (`auditor`) |", "| Code review (`code-reviewer`) |"):
        assert row in section, row
    assert "reviewer_models" in section
    assert re.search(r"claude-[a-z]+-\d", section) is None  # aliases, never model ids


def test_spec_grounding_runs_in_an_explore_subagent() -> None:
    assert "subagent_type: Explore" in text("skills/specifying-work-items/references/grounding.md")
    assert "Explore subagent" in text("skills/specifying-work-items/SKILL.md")
    assert "grounding report" in text("skills/specifying-work-items/references/audit.md")


def test_spec_amendments_are_reviewed_scoped_in_each_review_file() -> None:
    # #47 step 10 B1b (#10): each file is read on its own (the fork reads one, the auditor another), so each says
    # what an amendment's review covers and how it is logged.
    refs = "skills/specifying-work-items/references/"
    audit = text(refs + "audit.md")
    assert "## Auditing an amendment" in audit
    assert "git diff <approved commit> -- <spec>" in audit
    assert "every section that cites a superseded decision id" in audit
    assert '--reason "amendment D<n>"' in audit
    self_review = text(refs + "self-review.md")
    assert "**For an amendment**" in self_review and '--reason "amendment D<n>"' in self_review
    assert "every section that cites a superseded decision id" in self_review
    assert "For an amendment to an approved spec" in text(refs + "SPEC_REVIEW_MANIFEST.md")
    assert "For an amendment:" in text(refs + "SPEC_RUBRIC.md")
