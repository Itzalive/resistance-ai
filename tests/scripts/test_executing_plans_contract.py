from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO_ROOT / "skills" / "executing-plans"
SKILL_PATH = SKILL_DIR / "SKILL.md"
REFS = SKILL_DIR / "references"
SUBAGENTS_PATH = REFS / "subagents.md"
INLINE_PATH = REFS / "inline.md"
IMPLEMENTER_PATH = REFS / "implementer-prompt.md"
CHECKPOINT_PATH = REFS / "checkpoint-reviewer-prompt.md"
TESTING_PATH = REPO_ROOT / "skills" / "writing-plans" / "references" / "testing.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    assert heading in text, f"missing {heading}"
    return text.split(heading, 1)[1].split("\n## ", 1)[0]


def test_per_task_two_stage_review_is_gone() -> None:
    assert not (REFS / "spec-reviewer-prompt.md").exists()
    assert not (REFS / "code-quality-reviewer-prompt.md").exists()
    skill_text = read(SKILL_PATH)
    assert "two-stage review" not in skill_text.lower()
    assert "TodoWrite" not in skill_text
    for path in REPO_ROOT.joinpath("skills").rglob("*.md"):
        text = read(path)
        assert "spec-reviewer-prompt.md" not in text, path
        assert "code-quality-reviewer-prompt.md" not in text, path


def test_one_executor_per_group_with_no_fixed_tiers() -> None:
    # #144 point 4: one executor subagent per checkpoint group; fixed executor tiers are dropped.
    loop = section(read(SUBAGENTS_PATH), "## The loop")
    assert "Dispatch one executor for the group" in loop
    assert "stops on a failure it can't fix" in loop
    for path in (SKILL_PATH, SUBAGENTS_PATH, IMPLEMENTER_PATH):
        assert "**Tier:**" not in read(path) and "escalate one tier" not in read(path), path
    assert "since a subagent can't start one" in section(read(SKILL_PATH), "## Choose the path")
    assert "a second failed attempt at the same task gets a stronger model" in read(SKILL_PATH)  # kept without tiers


def test_checkpoint_finds_weak_tests_by_breaking_code_and_reading_criteria() -> None:
    # #144 point 5: faults counted only on an assertion, targeted faults, survivors get a test or a reason,
    # and a fresh reviewer reads the tests against the acceptance criteria.
    checkpoint_text = read(CHECKPOINT_PATH)
    assert "git archive HEAD | tar -x" in checkpoint_text
    assert "Read the tests against the acceptance criteria" in checkpoint_text
    assert "Judge the executor's fault record" in checkpoint_text
    assert "verified test code" in checkpoint_text
    assert "deviation" in checkpoint_text
    finding = section(read(SKILL_PATH), "## Finding weak tests")
    for rule in ("only when a test fails on an assertion", "from the code's contract, not from the test",
                 "gets a test, or a recorded reason it doesn't matter", "reads the tests against the acceptance criteria",
                 "**Left to judgement:**", "**Why**"):
        assert rule in finding, rule
    subagents = read(SUBAGENTS_PATH)
    assert "same reviewer" in section(subagents, "## Handling findings")
    assert "--skill executing-plans --phase CHECKPOINT_REVIEW" in subagents
    assert "--fault" in subagents and "--mnc-test" in subagents and "--mnc-change" in subagents


def test_plan_end_runs_suites_then_code_review_then_survivability() -> None:
    plan_end = section(read(SKILL_PATH), "## Plan end")

    suites = plan_end.index("full suites")
    review = plan_end.index("reviewing-code")
    survivability = plan_end.index("survivability")
    assert suites < review < survivability


def test_implementer_prompt_carries_executor_hygiene_rules() -> None:
    implementer_text = read(IMPLEMENTER_PATH)

    hygiene = section(implementer_text, "## Hygiene rules")
    assert "git stash" in hygiene
    assert "heredoc" in hygiene
    assert "between" in hygiene
    assert "after committing" in hygiene
    # #144 point 3: strict RED is dropped; work moves forward only.
    assert "RED before GREEN" not in implementer_text
    job = section(implementer_text, "## Your Job")
    assert "Work forward only" in job and "never rebase" in job


def test_coordinator_rules_and_inline_fast_path_are_named() -> None:
    skill_text = read(SKILL_PATH)

    coordinator = section(skill_text, "## Coordinator rules")
    assert "small verified fix" in coordinator
    assert "Resume" in coordinator

    choose = section(skill_text, "## Choose the path")
    assert "**one group**" in choose and "no trust-boundary change" in choose  # #144: was three tasks or fewer
    for ref in ("references/inline.md", "references/subagents.md", "references/implementer-prompt.md",
                "references/checkpoint-reviewer-prompt.md"):
        assert f"]({ref})" in skill_text, ref

    fast_path = section(read(INLINE_PATH), "## Inline fast path")
    assert "**one group**" in fast_path
    assert "no trust-boundary change" in fast_path
    assert "break the changed code" in fast_path and "checkpoint reviewer" in fast_path


def test_skill_is_a_build_stage_and_triages_first() -> None:
    skill_text = read(SKILL_PATH)
    front = skill_text.split("---", 2)[1]
    assert "user-invocable: false" in front
    assert "Loaded by the build phase" in front
    before = section(skill_text, "## Before you start")
    assert "resistance-engine:triaging-work" in before


def test_executor_refactors_and_prunes_tests_but_keeps_safety_tests() -> None:
    job = section(read(IMPLEMENTER_PATH), "## Your Job")
    assert "REFACTOR step, even when the tests already pass" in job
    assert "redundant" in job
    assert "security, privacy or data rule" in job
    assert job.index("must-not-change tests") < job.index("REFACTOR step") < job.index("Then commit")


def test_checkpoint_reviewer_checks_refactor_and_redundant_tests() -> None:
    steps = section(read(CHECKPOINT_PATH), "## What to do")
    assert "REFACTOR step happened" in steps
    assert "redundant" in steps
    assert "`critical`" in steps


def test_plan_writer_decides_tests_per_task() -> None:
    guide = read(TESTING_PATH)
    for heading in ("## 1. What the tests prove, or \"no test\" with the reason", "## 2. A REFACTOR step in every task",
                    "## 3. Tests the task makes redundant"):
        assert heading in guide, heading
    assert "security, privacy or data rule is never removed" in guide
    plans = read(REPO_ROOT / "skills" / "writing-plans" / "SKILL.md")
    assert "](references/testing.md)" in plans
    assert "](references/testing-anti-patterns.md)" in plans


def test_executing_a_plan_covers_plan_end_without_asking() -> None:
    # X1, X3, X4 on 0.9.8: 8 of 10 runs stopped before plan end or skipped survivability, citing the request's
    # scope or the checkpoint's mutations (#47 step 10 A4, B27).
    skill_text = read(SKILL_PATH)
    intro = skill_text.split("## Before you start", 1)[0]
    assert "covers plan end" in intro
    assert "without stopping to ask" in intro
    assert "chaos lane" in intro and "whole branch" in intro
    assert "by a reviewer or by hand" in intro and "at least one probe" in intro
    plan_end = section(skill_text, "## Plan end")
    assert "survivability" in plan_end
    # GREEN on d5ce713: 3 of 9 runs still skipped survivability and 6 of 9 skipped ship (#47 step 10 A4).
    assert "`CODE_REVIEW` entry" in plan_end and "`SURVIVABILITY` entry" in plan_end
    assert "even when the owner merges" in plan_end


def test_inline_path_is_named_before_the_first_task_and_keeps_the_gates() -> None:
    choose = section(read(SKILL_PATH), "## Choose the path")
    assert "Before the first group, say which path" in choose
    fast_path = section(read(INLINE_PATH), "## Inline fast path")
    assert "not the gates" in fast_path
    assert "Say that you are taking the inline fast path" not in fast_path


def test_ship_runs_survivability_when_no_entry_covers_the_branch() -> None:
    # X2 on 0.9.8: 3 of 3 runs loaded ship directly and never ran survivability.
    ship = read(REPO_ROOT / "skills" / "ship" / "SKILL.md")
    before = section(ship, "## Before you start")
    assert "**Survivability.**" in before
    assert "`SURVIVABILITY` entry" in before
    assert "resistance-engine:survivability" in before
    assert "Low" in before


def test_code_is_written_with_the_edit_tools_inline_and_in_executors() -> None:
    # The RED-on-its-own rule went with strict test-first (#144 point 3); the heredoc rule stays.
    fast_path = section(read(INLINE_PATH), "## Inline fast path")
    assert "edit and write tools" in fast_path
    assert "heredoc" in section(read(IMPLEMENTER_PATH), "## Hygiene rules")


def test_spec_holes_name_the_amendment_path_and_mnc_tests_must_pass() -> None:
    # #49 loose ends from B1b's review, and #113 (B1c).
    skill = " ".join((REPO_ROOT / "skills/executing-plans/SKILL.md").read_text(encoding="utf-8").split())
    assert ('back to the spec as an amendment (`specifying-work-items`, "Amending an approved spec"), and the tasks '
            "that depend on it resume after its sign-off") in skill
    subagents = (REPO_ROOT / "skills/executing-plans/references/subagents.md").read_text(encoding="utf-8")
    assert "High spec holes: go back to the spec as an amendment" in subagents
    # #162 D8: a High decision of the other three kinds is the owner's, in the design.
    assert ("a High decision of the other three kinds, on work with a spec, goes to the owner, is recorded in the design and "
            "raises the plan's **Risk** line to High") in skill
    assert ("other High decisions on work with a spec go to the owner and are recorded in the plan, which raises its "
            "**Risk** line to High (with no spec, the work goes back to `design`)") in subagents
    assert "Low and Medium ones become rows in the plan's `## Assumptions`" in subagents
    implementer = " ".join((REPO_ROOT / "skills/executing-plans/references/implementer-prompt.md")
                           .read_text(encoding="utf-8").split())
    assert "A must-not-change test is the exception to \"any order\": it records today's behaviour, so it must pass before any production change" in implementer
    assert "If one fails, stop and report PLAN_HOLE" in implementer
    assert "the coordinator decides what happens to it" in implementer
    assert ("a High one, or any test of a security, privacy or data rule, goes to the owner and the spec; a Low or Medium "
            "one gets an `## Assumptions` row with the observed behaviour, and the plan, never the executor, rewrites the "
            "test to it") in skill
