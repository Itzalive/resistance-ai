from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLANS_DIR = REPO_ROOT / "skills" / "writing-plans"
SKILL_PATH = PLANS_DIR / "SKILL.md"
REFS = PLANS_DIR / "references"
REVIEWER_PATH = PLANS_DIR / "plan-document-reviewer-prompt.md"
EVIDENCE_PATH = REPO_ROOT / "docs" / "evidence" / "writing-plans" / "alignment-check-evidence.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def task_template(skill_text: str) -> str:
    match = re.search(r"^## Task Structure\n(.*?)(?=\n## )", skill_text, re.DOTALL | re.MULTILINE)
    assert match, "missing Task Structure section"
    return match.group(1)


def test_plan_has_required_caller_and_test_sweep_table() -> None:
    skill_text = read(REFS / "callers.md")

    assert "## Caller and test sweep" in skill_text
    assert "| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |" in skill_text
    for directory in ("scripts", "evals"):
        assert directory in skill_text.split("## Caller and test sweep")[1].split("\n## ")[0]


def test_every_task_names_tier_callers_reviewer_items_and_pinning() -> None:
    template = task_template(read(SKILL_PATH))

    assert "**Tier:** fast | standard | strong" in template
    assert "**Callers that move with this task:**" in template
    assert "**Reviewer looks at:**" in template
    assert "**Pinned by:**" in template


def test_sizing_is_by_rule_with_no_line_target() -> None:
    skill_text = read(SKILL_PATH)

    assert "## Sizing by rule" in skill_text
    sizing = skill_text.split("## Sizing by rule")[1].split("\n## ")[0]
    assert "one behaviour per task" in sizing
    assert "at most two entry paths" in sizing
    assert "never a target" in sizing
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
    reviewer_gate = read(REVIEWER_PATH).split("**10. Trust-boundary table**")[1].split("**11.")[0]

    for text in (trust, reviewer_gate):
        assert "model-facing" not in text
        for sink in ("model prompt", "query", "shell", "template", "deserialiser", "file path"):
            assert sink in text, sink
        assert "read back later" in text
    assert "Untrusted means" in trust
    assert "| Producer or reader | Where it is used | Text it receives |" in skill_text


def test_size_and_checkpoint_numbers_are_overlay_defaults() -> None:
    skill_text = read(SKILL_PATH)
    sizing = skill_text.split("## Sizing by rule")[1].split("\n## ")[0]
    checkpoints = skill_text.split("## Checkpoints")[1].split("\n## ")[0]

    assert "PLAN_WRITING.md" in sizing
    assert "public surface" in sizing
    assert "PLAN_WRITING.md" in checkpoints


def test_checkpoints_are_planned_for_the_execution_model() -> None:
    skill_text = read(SKILL_PATH)

    assert "## Checkpoints" in skill_text
    assert "| Checkpoint | After task | Tasks covered | Reviewer looks at |" in skill_text


def test_unified_coherence_check_is_renamed_to_alignment_check() -> None:
    assert EVIDENCE_PATH.exists()
    assert not (PLANS_DIR / "unified-coherence-check-evidence.md").exists()
    assert "# Alignment check" in read(REFS / "alignment.md")

    for path in [*REPO_ROOT.joinpath("skills").rglob("*.md"), REPO_ROOT / "README.md"]:
        assert "Unified Coherence" not in read(path), path


def test_reviewer_checks_per_task_rule_and_completeness_not_length() -> None:
    reviewer_text = read(REVIEWER_PATH)

    assert "Caller and test sweep" in reviewer_text
    assert "per-task rule" in reviewer_text
    assert "Never reject a plan for its length" in reviewer_text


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
    "verification.md": ("8.", "run its checks"),
    "self-review.md": ("10.", "self-review in a fork"),
    "alignment.md": ("10.", "For Medium and High"),
}


def test_each_reference_is_loaded_at_its_step_with_its_condition() -> None:
    steps = {line.split(" ", 1)[0]: line for line in read(SKILL_PATH).splitlines() if re.match(r"\d+\. ", line)}
    for name, (step, condition) in CONDITIONAL_REFERENCES.items():
        assert (REFS / name).is_file(), name
        line = steps[step]
        assert f"](references/{name})" in line, name
        assert condition in line, name
    # Pre-plan verification runs for every plan, not only behind step 8's trust-boundary condition.
    step8 = steps["8."]
    assert step8.index(". Then load [references/verification.md]") > step8.index("](references/trust-boundary.md)")


def test_spec_ingestion_proof_is_produced_and_handed_to_the_auditor() -> None:
    assert "keep that command and its output" in steps_line("1.")
    assert "spec-ingestion" in read(REFS / "alignment.md")
    assert "spec-ingestion proof" in read(REVIEWER_PATH).lower()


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
    assert "## Assumptions" in read(REFS / "self-review.md")
    rubric = read(REVIEWER_PATH).split("**4. Open decisions**")[1].split("**5.")[0]
    assert "PLAN DRIFT" in rubric and "SPEC INCOMPLETE" in rubric
    assert "Any decision made in the plan is a SPEC INCOMPLETE rejection" not in rubric


# Rules the wording pass kept (A2 code review): pinned so a later edit can't drop them silently.
KEPT_RULES = (
    "test at least two of them, at least one a negative test",
    "each test uses its own data or transaction",
    "ask one specific question before writing steps",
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


def test_rubric_allows_classified_assumptions_and_plans_without_a_spec() -> None:
    rubric = read(REVIEWER_PATH)
    gate16 = rubric.split("**16. No invented behaviour**")[1].split("## Scratch work")[0]
    assert "classified row in `## Assumptions`" in gate16
    assert "With no spec" in rubric.split("**2. Spec-ingestion evidence**")[1].split("**3.")[0]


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
    for path in (SKILL_PATH, REFS / "alignment.md", Path("skills/writing-plans/plan-document-reviewer-prompt.md")):
        assert "decision register" not in read(path), path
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
    assert "The executor stops with a plan hole and never edits the test to pass." in testing
    assert "today's behaviour as observed and the criterion it corrects, and the test is rewritten to that row" in testing
    assert "a High one goes to the owner and back to the spec as an amendment" in testing
    step = read(SKILL_PATH).split("\n7. ", 1)[1].split("\n8. ", 1)[0]
    assert "must-not-change tests first" in step
    reviewer = " ".join(read(Path("skills/writing-plans/plan-document-reviewer-prompt.md")).split())
    assert "does the first task write one test per criterion (`MNC1`…`n`)" in reviewer
    assert "Does a failure stop the executor, who never edits the test" in reviewer
    assert "must-not-change task is exempt: it changes no production code" in reviewer
    for name in ("self-review.md", "alignment.md"):
        assert "must-not-change task is exempt: it changes no production code" in " ".join(read(REFS / name).split())
    assert "is green on its own commit, and the one-behaviour and negative-test rules" in testing
    assert "A failing test of a security, privacy or data rule is High whatever its first class" in testing
