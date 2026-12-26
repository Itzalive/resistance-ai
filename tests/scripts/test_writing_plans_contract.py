from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLANS_DIR = REPO_ROOT / "skills" / "writing-plans"
SKILL_PATH = PLANS_DIR / "SKILL.md"
REFS = PLANS_DIR / "references"
EVIDENCE_PATH = REPO_ROOT / "docs" / "evidence" / "writing-plans" / "alignment-check-evidence.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def task_template(skill_text: str) -> str:
    match = re.search(r"^## Task Structure\n(.*?)(?=\n## )", skill_text, re.DOTALL | re.MULTILINE)
    assert match, "missing Task Structure section"
    return match.group(1)


def test_plan_has_required_callers_table_without_literal_edits() -> None:
    # #144 point 1: the plan names each caller and what changes there; the code is written on the branch.
    skill_text = read(REFS / "callers.md")

    assert "## Callers and blast radius" in skill_text
    assert "| Changed | Caller, test, fake, mock or assert | Kind | Task | What changes |" in skill_text
    assert "Literal edit" not in skill_text
    for directory in ("scripts", "evals"):
        assert directory in skill_text


def test_every_task_is_an_outcome_with_criteria_callers_and_tests() -> None:
    # #144 points 1 and 4: tasks are outcomes; tiers, "Reviewer looks at" and "Pinned by" are gone.
    template = read(SKILL_PATH).split("## Tasks", 1)[1].split("\n## ", 1)[0]

    for field in ("**Covers:**", "**Files:**", "**Callers:**", "**Decisions:**", "**Tests:**", "**After:**"):
        assert field in template, field
    for gone in ("**Tier:**", "**Reviewer looks at:**", "**Pinned by:**"):
        assert gone not in read(SKILL_PATH), gone


def test_sizing_is_by_rule_with_no_line_target() -> None:
    skill_text = read(SKILL_PATH)

    assert "## Sizing by rule" in skill_text
    sizing = skill_text.split("## Sizing by rule")[1].split("\n## ")[0]
    assert "one behaviour per task" in sizing
    assert "at most two entry paths" in sizing
    assert "never a target" in sizing
    # #196: only the owner's limit applies, and nothing is packed or cut to meet it.
    assert "**A size limit the owner gives for this work applies.** Quote it in the header" in sizing
    assert "Never merge tasks, or drop a behaviour, a test or a gate, to fit; when only that would fit, ask." in sizing
    assert "## Chunking and context protection" not in skill_text
    assert not re.search(r"\b\d[\d,]*[- ]line (cap|limit|target)", skill_text)


def test_trust_boundary_table_and_open_decisions_go_back_to_spec() -> None:
    skill_text = read(SKILL_PATH)

    assert "## Trust-boundary table" in read(REFS / "trust-boundary.md")
    section = skill_text.split("## Open decisions and assumptions")[1].split("\n## Sizing")[0]
    assert "amend the spec" in section.split("**High:**")[1].split("**Low or Medium:**")[0]
    assert "| Id | Assumption | Class | Evidence | If it changes |" in section


def test_trust_boundary_gate_covers_every_interpreting_sink_not_only_models() -> None:
    skill_text = read(REFS / "trust-boundary.md")
    trust = skill_text.split("Required when untrusted input")[1]
    step8 = steps_line("8.")

    for text in (trust, step8):
        assert "model-facing" not in text
        for sink in ("model prompt", "query", "shell", "template", "deserialiser", "file path"):
            assert sink in text, sink
    assert "read back later" in trust and "read back" in step8
    assert "Untrusted means" in trust
    assert "| Producer or reader | Where it is used | Text it receives |" in skill_text


def test_size_and_checkpoint_numbers_are_overlay_defaults() -> None:
    skill_text = read(SKILL_PATH)
    sizing = skill_text.split("## Sizing by rule")[1].split("\n## ")[0]
    checkpoints = skill_text.split("\n## Checkpoints", 1)[1].split("\n## ")[0]

    assert "PLAN_WRITING.md" in sizing
    assert "public surface" in sizing
    assert "PLAN_WRITING.md" in checkpoints


def test_checkpoints_are_groups_drawn_by_shared_context() -> None:
    # #144 point 4: one executor per group, so groups are drawn by shared files and decisions.
    checkpoints = read(SKILL_PATH).split("\n## Checkpoints", 1)[1].split("\n## No gaps")[0]

    assert "| Group | Tasks | Shared context | Full suite |" in checkpoints
    assert "share files and decisions" in checkpoints and "exactly one group" in checkpoints


def test_the_alignment_check_is_gone_and_its_evidence_kept() -> None:
    # #144 point 7: the separate alignment pass is dropped; its evidence stays as history.
    assert EVIDENCE_PATH.exists()
    assert not (REFS / "alignment.md").exists()
    assert not (PLANS_DIR / "plan-document-reviewer-prompt.md").exists()
    assert not (REFS / "verification.md").exists()

    for path in [*REPO_ROOT.joinpath("skills").rglob("*.md"), REPO_ROOT / "README.md"]:
        assert "Unified Coherence" not in read(path), path


def test_mechanical_checks_run_first_and_self_review_is_one_pass() -> None:
    # #144 point 8: scripts check what they can; one LLM pass, Medium and High only, no looping.
    step10 = steps_line("10.")
    assert 'check-plan.py" <plan> --spec <spec>' in step10
    assert "For Medium and High, then run one self-review pass in a fork" in step10
    review = read(REFS / "self-review.md")
    assert "Don't loop" in review and "per-task rule" in review
    assert "a High row with no owner decision recorded" in review
    front = read(SKILL_PATH).split("---", 2)[1]
    assert 'Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-plan.py" *)' in front


def test_writing_plans_names_no_superpowers_paths() -> None:
    for path in PLANS_DIR.rglob("*.md"):
        assert "superpowers" not in read(path).lower(), path


# Each conditional reference is loaded at a numbered step, with its condition, so the
# condition survives compaction (design §9).
CONDITIONAL_REFERENCES = {
    "callers.md": ("5.", "fixture, output or behaviour"),
    "dependencies.md": ("5.", "architecture model"),
    "manual-steps.md": ("6.", "manual configuration"),
    "trust-boundary.md": ("8.", "untrusted input"),
    "self-review.md": ("10.", "For Medium and High"),
}


def test_each_reference_is_loaded_at_its_step_with_its_condition() -> None:
    steps = {line.split(" ", 1)[0]: line for line in read(SKILL_PATH).splitlines() if re.match(r"\d+\. ", line)}
    for name, (step, condition) in CONDITIONAL_REFERENCES.items():
        assert (REFS / name).is_file(), name
        line = steps[step]
        assert f"](references/{name})" in line, name
        assert condition in line, name


def test_the_spec_is_read_and_the_design_grounded_before_tasks() -> None:
    # The ingestion proof was for the alignment auditor (#144 point 7); reading and grounding stay.
    assert "Read the approved spec" in steps_line("1.")
    assert "Read them; don't recall them." in steps_line("2.")


def steps_line(step: str) -> str:
    return next(line for line in read(SKILL_PATH).splitlines() if line.startswith(step + " "))


def test_sections_dropped_by_the_split_stay_gone() -> None:
    skill_text = read(SKILL_PATH)
    for heading in ("## When to Use", "## When NOT to Use", "## Common rationalizations", "## Process Flow",
                    "## Tabula Rasa Mandate", "## Remember", "## Bite-Sized Task Granularity"):
        assert heading not in skill_text, heading


def test_low_and_medium_decisions_are_assumptions_with_their_cost_of_change() -> None:
    """#68 and the owner's rule of 2026-12-06: only High blocks; every other call is listed with what changing it costs."""
    section = read(SKILL_PATH).split("## Open decisions and assumptions")[1].split("\n## Sizing")[0]
    assert "Every plan with no spec has one" in section
    assert "**If it changes**" in section
    assert "## Assumptions" in read(SKILL_PATH.parent / "scripts" / "check-plan.py")  # checked, not just asked for


# Rules the wording pass kept (A2 code review): pinned so a later edit can't drop them silently.
KEPT_RULES = (
    "test at least two of them, at least one a negative test",
    "each test uses its own data or transaction",
    "ask one specific question before writing tasks",
    "`[REJECTED - SPEC INCOMPLETE]`",
    "Don't invent timeouts, retries, contracts or fallbacks",
    "each threshold is tested at, below and above it",
    "dependencies come before consumers",
    "without weakening a test or gate",
)


def test_rules_kept_by_the_wording_pass_stay() -> None:
    text = read(SKILL_PATH)
    for rule in KEPT_RULES:
        assert rule in text, rule


def test_only_the_four_kinds_go_to_the_owner() -> None:
    # #144 point 2 with #162's escalation rule: the model makes every other design decision, with its reason.
    section = " ".join(read(SKILL_PATH).split("## Open decisions and assumptions")[1].split("\n## Sizing")[0].split())
    high = section.split("**High:**")[1].split("**Low or Medium:**")[0]
    for kind in ("changes behaviour the spec doesn't settle", "can't be undone cheaply", "accepts a risk",
                 "cross-cutting"):
        assert kind in high, kind
    assert "Make it, record it with its reason" in section


def test_execution_classifies_a_missing_decision() -> None:
    plans = (REPO_ROOT / "skills" / "executing-plans" / "SKILL.md").read_text(encoding="utf-8")
    assert "a Low or Medium one becomes a new row in the plan's `## Assumptions`" in plans
    ship = (REPO_ROOT / "skills" / "ship" / "SKILL.md").read_text(encoding="utf-8")
    assert "Medium rows of the plan's `## Assumptions`" in ship


def test_mock_guide_keeps_its_lessons_in_plain_rules() -> None:
    """A3 (#47 step 10): the anti-patterns reference keeps its lessons without the old devices."""
    guide = (PLANS_DIR / "references" / "testing-anti-patterns.md").read_text(encoding="utf-8")
    for lesson in ["not the mock's", "test-only methods out of production code", "Know what a mock removes",
                   "as complete as the real thing", "When the mock outgrows the test", "Loaded by `writing-plans` step 7"]:
        assert lesson in guide, lesson
    for device in ["Iron Law", "NEVER", "Red Flags", "Gate Function", "human partner", "Bottom Line"]:
        assert device not in guide, device


def test_plan_wording_matches_the_spec_decision_log_and_amendment_path() -> None:
    # #47 step 10 B1b (#10): the names writing-plans uses are the ones specifying-work-items defines.
    section = " ".join(read(SKILL_PATH).split("## Open decisions and assumptions")[1].split("\n## Sizing")[0].split())
    assert "(`specifying-work-items`, \"Amending an approved spec\")" in section
    assert "Cite the spec's decision ids (`D2`, or the latest row superseding it)" in section
    spec = read(Path("skills/specifying-work-items/SKILL.md"))
    assert "## Amending an approved spec" in spec
    assert "## Decision log" in read(Path("skills/specifying-work-items/references/spec-template.md"))
    assert "decision register" not in read(SKILL_PATH)
    assert "take it back to the spec as an amendment" in read(REFS / "trust-boundary.md")
    high = section.split("**High:**")[1].split("**Low or Medium:**")[0]
    assert "Write tasks after the amendment's sign-off." in high


def test_spec_gap_pass_for_a_later_work_item() -> None:
    # #10 Part A item 4: before planning a later item, its rules are checked against what earlier items built.
    step = read(SKILL_PATH).split("\n3. ", 1)[1].split("\n4. ", 1)[0]
    assert "List open decisions and classify each" in step
    assert "For a feature's later work item, each spec rule clashing with earlier items' code is an open decision." in step


def test_must_not_change_tests_come_first_and_pass() -> None:
    # #113 (B1c): characterisation tests through the existing seam, passing on today's code, before any change.
    testing = " ".join(read(REFS / "testing.md").split())
    assert "## 4. Must-not-change tests come first, and pass" in read(REFS / "testing.md")
    assert "the plan's first task writes one test per criterion (`MNC1`…`n`)" in testing
    assert "before any task changes production code" in testing
    assert "Each must **pass** on today's code" in testing and "Mark them **Permanent**." in testing
    assert "The checkpoint records their ids, and a later change to one needs a logged reason" in testing
    assert "The executor stops with a plan hole and never edits the test to pass." in testing
    assert "today's behaviour as observed and the criterion it corrects, and the test is rewritten to that row" in testing
    assert "a High one goes to the owner and back to the spec as an amendment" in testing
    step = read(SKILL_PATH).split("\n7. ", 1)[1].split("\n8. ", 1)[0]
    assert "must-not-change tests first" in step
    assert "must-not-change task is exempt: it changes no production code" in " ".join(read(REFS / "self-review.md").split())
    assert "is green on its own commit, and the one-behaviour and negative-test rules" in testing
    assert "A failing test of a security, privacy or data rule is High whatever its first class" in testing


def test_only_a_behaviour_decision_amends_the_spec() -> None:
    # #162 point 4 (D8, D17): the other three kinds are the owner's decision in the design, not a spec amendment.
    section = " ".join(read(SKILL_PATH).split("## Open decisions and assumptions")[1].split("\n## Sizing")[0].split())
    high = section.split("**High:**")[1].split("**Low or Medium:**")[0]
    assert "Only a decision that changes behaviour goes on to amend the spec" in high
    assert "The other three kinds are design decisions: the owner decides them in the design" in high
    assert "raise the plan's **Risk** line to High" in high
    assert "and they don't amend the spec" in high
    assert "A cross-cutting one also becomes a decision record (`resistance-engine:defining-architecture`)" in high


def test_a_second_design_for_one_spec_goes_back_to_the_shard_step() -> None:
    # #162 point 3 (D6): with a spec, a design that needs more than one document is a missed shard.
    scope = " ".join(read(SKILL_PATH).split("## Scope: one plan or several")[1].split("\n## ")[0].split())
    assert ("With a spec, a design that needs more than one document is a missed shard: take it back to "
            "`specifying-work-items`' shard step") in scope
    sizing = " ".join(read(SKILL_PATH).split("## Sizing by rule")[1].split("\n## ")[0].split())
    assert "with a spec, that split goes back to its shard step" in sizing


def test_known_issues_are_carried_into_the_design() -> None:
    # #162 Audit rule (D10): the spec's known issues are handed to the design, which check-plan enforces.
    step = read(SKILL_PATH).split("\n1. ", 1)[1].split("\n2. ", 1)[0]
    assert "carry each of its known issues (`K<n>`) into the design's `## Known issues`" in step


def test_trust_rule_places_are_found_by_the_design() -> None:
    # #162 D3: the intent states the trust rule; the design finds every place it applies.
    boundary = " ".join(read(REFS / "trust-boundary.md").split())
    assert "the places it applies are the design's to find" in boundary
    assert "A trust rule the spec doesn't state at all is a spec gap: take it back to the spec as an amendment." in boundary


def test_the_other_three_kinds_never_amend() -> None:
    # #162 point 4 (D8, D17): after "The other three kinds", nothing sends them to the spec.
    section = " ".join(read(SKILL_PATH).split("## Open decisions and assumptions")[1].split("\n## Sizing")[0].split())
    high = section.split("**High:**")[1].split("**Low or Medium:**")[0]
    tail = high.split("The other three kinds are design decisions")[1]
    assert "amendment" not in tail and "amend the spec" not in tail.replace("don't amend the spec", "")


def test_step_4_split_with_a_spec_is_a_shard_question() -> None:
    # #162 point 3 (D6): step 4's split is the sizing rule's, which sends a spec's split to the shard step.
    step = read(SKILL_PATH).split("\n4. ", 1)[1].split("\n5. ", 1)[0]
    assert step == "Count entry paths and apply the sizing rule; propose a split before writing tasks if it fails."


def test_a_design_decision_names_its_owner_and_waits_for_sign_off() -> None:
    # #162 D8: recorded with the owner's name and date; tasks wait for it; known issues have a heading.
    text = read(SKILL_PATH)
    section = " ".join(text.split("## Open decisions and assumptions")[1].split("\n## Sizing")[0].split())
    assert "the plan records the decision with the owner's name and date under `## Approach`" in section
    assert "write the tasks that rely on it after that sign-off" in section
    assert "(`resistance-engine:defining-architecture`), with its obligations" in section
    assert "- **`## Known issues`** (when the spec hands any down)" in text
