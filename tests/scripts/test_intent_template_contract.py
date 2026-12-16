"""Contract tests: the spec template holds only intent (#162, the owner's 2026-12-16 review, D22 and D23).

Gaps grow with spec text, so the spec keeps what the owner signs off and the design document takes the rest:
the scored register, the controls and gaps, the tests that pin must-not-change rows, and assumptions about code.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REFS = REPO / "skills/specifying-work-items/references"
MAIN_TEMPLATE_WORDS = 960  # spec-template.md on main before #162


def raw(name: str) -> str:
    return (REFS / name).read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def template_sections() -> list[str]:
    # The sections the spec holds: list items, and the closing "Then `## Decision log`" line.
    return re.findall(r"(?:^\s*(?:\d+\.|-) \*\*|^Then )`## ([^`]+)`", raw("spec-template.md"), re.M)


def test_the_template_lists_the_intent_sections_and_three_gated_ones() -> None:
    assert template_sections() == [
        "Problem", "Slices", "Behaviour rules", "Capability grounding", "Assumptions surface", "Risk",
        "Acceptance criteria", "Must not change", "Non-goals", "Open questions", "Known issues", "Closed risks",
        "Decision log",
    ]
    for gone in ("## Evidence", "## Threat model", "## Risk register"):
        assert gone not in raw("spec-template.md"), gone


def test_risk_keeps_the_intent_half_and_names_the_design_for_the_rest() -> None:
    risk = flat(raw("spec-template.md")).split("`## Risk`", 1)[1].split("`## Acceptance criteria`", 1)[0]
    for label in ("**Who could be harmed, and how**", "**Must never happen**", "**Accepted risks**"):
        assert label in risk, label
    assert "for a High security, privacy or AI lens, the attacker and the access they have" in risk
    assert "**Must never happen**: each with the rule or criterion that checks it" in risk  # code review, Task 9
    assert "A risk that changes the intent goes into a behaviour rule, a non-goal or a criterion" in risk
    assert ("The scored register, the controls in place, the gaps they leave and the control for each gap are the "
            "design's") in risk


def test_must_not_change_keeps_behaviour_and_names_the_design_for_the_tests() -> None:
    mnc = flat(raw("spec-template.md")).split("`## Must not change`", 1)[1].split("`## Non-goals`", 1)[0]
    assert "the user-visible behaviour today that must still hold" in mnc
    assert "The tests that pin each, and their files, are the design's" in mnc
    assert "entry point" not in mnc and "lines" not in mnc


def test_assumptions_about_code_go_to_the_design() -> None:
    surface = flat(raw("spec-template.md")).split("`## Assumptions surface`", 1)[1].split("`## Risk`", 1)[0]
    assert "the assumptions about behaviour and users" in surface
    assert "Assumptions about code go in the design's `## Assumptions`" in surface


def test_closed_risks_is_only_for_a_closure_by_existing_code() -> None:
    closed = flat(raw("spec-template.md")).split("`## Closed risks`", 1)[1].split("## Decision log", 1)[0]
    assert "only for a risk closed by a control already in the code, which sets the class before any design exists" in closed
    for part in ("the test file", "the entry point", "the control's file and lines", "the mutant output",
                 "`Closed: MNC<n> @ <commit>`"):
        assert part in closed, part


def test_the_template_is_shorter_than_mains() -> None:
    words = len(raw("spec-template.md").split())
    assert words < MAIN_TEMPLATE_WORDS - 150, words  # the rest is gate text pinned elsewhere (status lines, decision log)


def test_the_rubric_and_standards_grade_the_intent_half_only() -> None:
    rubric = flat(raw("SPEC_RUBRIC.md"))
    assert "Where a threat model is needed" not in rubric
    assert ("Does `## Risk` say who could be harmed and how (for a High security, privacy or AI lens, the attacker "
            "and their access), what must never happen, and which risks the owner accepts?") in rubric
    assert "is every must-never-happen item a rule or criterion that checks it?" in rubric
    assert ("Grade the intent only: the register, the controls and the tests are the design's, and their absence "
            "here is not a finding.") in rubric  # code review, Task 9
    standards = flat(raw("standards.md"))
    assert "Write a `## Threat model`" not in standards
    assert "the controls in place, the gaps they leave and each gap's control are the design's" in standards


def test_the_spec_time_assessor_aims_at_the_intent() -> None:
    spec_risk = flat(raw("spec-risk.md"))
    assert "Put its register in `## Risk`" not in spec_risk
    assert ("For each risk it reports the rule, non-goal, criterion or accepted risk that answers it, or that it is "
            "the design's") in spec_risk
    assert "a design-level risk goes in `## Known issues` as a `K<n>`" in spec_risk
    agent = flat((REPO / "agents/risk-assessor.md").read_text(encoding="utf-8"))
    assert ("For a spec, say for each risk whether it changes the intent, and the rule, non-goal, criterion or "
            "accepted risk that would answer it; the rest is the design's") in agent


def test_the_design_takes_what_the_spec_no_longer_holds() -> None:
    register = flat((REPO / "skills/writing-plans/references/spec-register.md").read_text(encoding="utf-8"))
    assert "Loaded at step 9 when the spec has `## Closed risks`" in register
    assert "The plan's assessor scores every risk again; the spec's known issues and accepted risks are its input" in register


def test_the_design_tests_each_spec_mnc_row() -> None:
    # G6: the spec's Must not change is behaviour; the design gives each row its test (#162 D22).
    plans = flat((REPO / "skills/writing-plans/SKILL.md").read_text(encoding="utf-8"))
    assert "**`## Must not change`** (the test for each spec `MNC` row, and rows the plan adds" in plans


def test_the_grounding_report_goes_to_the_auditor_and_design() -> None:
    # G6, G7: with `## Evidence` gone, the report goes to the auditor; the design grounds again (#162 D22).
    grounding = flat(raw("grounding.md"))
    assert "## Evidence" not in grounding and "keep that evidence" not in grounding
    assert "Pass the report to the auditor, who checks it against the code; it doesn't go in the spec." in grounding
    assert "The design grounds again against the code it changes (`writing-plans` step 2)." in grounding


def test_a_rise_to_high_asks_who_could_be_harmed() -> None:
    # G6: a rise to High writes the intent half of the threat model, not the design half (#162 D22).
    audit = flat(raw("audit.md"))
    rise = audit.split("## When the class rises to High", 1)[1]
    assert "with who could be harmed and how, as the lenses call for (`## Risk`)" in rise
    assert "threat model" not in rise
    assert "the `risk-assessor`'s new or changed answers in the spec" in audit
    assert "the evidence for the spec's claims;" in audit and "as the spec's evidence" not in audit  # G6 round 2
    design = flat((REPO / "skills/design/SKILL.md").read_text(encoding="utf-8"))
    assert "a threat model sized to the attacker" not in design and "who could be harmed, sized to the attacker" in design


def test_a_proposed_acceptance_waits_for_sign_off_not_the_draft() -> None:
    # e10 (2026-12-16): with "owner and date" alone, a High run stopped before the body to ask an acceptance
    # question that main's run asked at sign-off. A proposed acceptance goes with the sign-off request.
    template = flat(raw("spec-template.md"))
    assert ("**Accepted risks**: each with the owner and date, or \"none\"; propose one as an open question for "
            "sign-off, without stopping the draft.") in template


def test_known_issues_take_audit_and_assessor_findings() -> None:
    # Code review, Task 9: spec-risk.md routes design-level risks to Known issues too.
    template = flat(raw("spec-template.md"))
    assert "**`## Known issues`** — audit and `risk-assessor` findings that don't touch intent" in template
    assert "a design-level risk goes in `## Known issues` as a `K<n>`" in flat(raw("spec-risk.md"))


def test_grounding_must_not_change_claims_are_what_users_see() -> None:
    # Code review, Task 9: the template's Must not change is user-visible behaviour; callers are the design's.
    grounding = flat(raw("grounding.md"))
    assert "the callers that share the function" not in grounding
    assert "today's user-visible behaviour, with the values a test would use: the default path, the access rules" in grounding


TRIAGE_HARM = ("saying who could be harmed and how (for a High security, privacy or AI lens, the attacker and their "
               "access) and what must never happen")
# The only sentences in triaging-work that may say "threat model": Re-triage's two, which Task 11 left as they are.
TRIAGE_THREAT_MODEL_SENTENCES = (
    "write the spec or threat model the new class needs before the work continues.",
    "with the threat model the new class needs in the design;",
)


def test_triage_gives_a_high_spec_the_intent_half_only() -> None:
    # Task 11 (#162 D22): a High spec says who could be harmed and what must never happen; the controls are the design's.
    triage = flat((REPO / "skills/triaging-work/SKILL.md").read_text(encoding="utf-8"))
    gates = triage.split("3. **Apply the class's gates**", 1)[1].split("4. ", 1)[0]
    assert (f"still gets a spec, {TRIAGE_HARM}, with the controls in the design, and the owner's answer before "
            "anything irreversible.") in gates
    spec_row = next(l for l in (REPO / "skills/triaging-work/SKILL.md").read_text(encoding="utf-8").splitlines()
                    if l.startswith("| Spec |"))
    assert f"`specifying-work-items`, whatever the size, {TRIAGE_HARM}; the controls go in the design |" in spec_row
    rest = triage
    for sentence in TRIAGE_THREAT_MODEL_SENTENCES:
        assert sentence in rest, sentence
        rest = rest.replace(sentence, "")
    assert "threat model" not in rest.lower()
