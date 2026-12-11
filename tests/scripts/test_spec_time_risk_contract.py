"""Contract tests for spec-time risk assessment and Closed risks (#142, #79).

The spec is docs/specs/2026-12-10-142-spec-time-risk-assessment.md. The MNC tests pin
today's behaviour the change must keep; the AC tests pin the new rules.
"""

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


def flat(s: str) -> str:
    return " ".join(s.split())


def step(path: str, number: int) -> str:
    """Numbered checklist item `number` of `path`, up to the next item or heading."""
    body = text(path)
    start = body.index(f"\n{number}. ")
    rest = body[start + 1:]
    end = re.search(rf"\n(?:{number + 1}\. |## )", rest)
    return rest[: end.start()] if end else rest


def section(path: str, heading: str) -> str:
    body = text(path)
    start = body.index(heading)
    rest = body[start + len(heading):]
    end = re.search(r"\n## ", rest)
    return rest[: end.start()] if end else rest


SWI = "skills/specifying-work-items/SKILL.md"
AUDIT = "skills/specifying-work-items/references/audit.md"
RISK = "skills/assessing-risk/SKILL.md"
PLANS = "skills/writing-plans/SKILL.md"
PROMPT = "skills/writing-plans/plan-document-reviewer-prompt.md"
REVIEW = "skills/reviewing-code/SKILL.md"
REVIEWER = "skills/reviewing-code/code-reviewer.md"


# --- Must not change ---------------------------------------------------------------

def test_mnc1_medium_step_11_has_no_risk_assessor() -> None:
    """MNC1: a Medium spec's step 11 is check-spec, self-review, audit; any risk-assessor
    dispatch in step 11 is conditioned on High."""
    s = flat(step(SWI, 11))
    assert "check-spec.py" in s and "references/self-review.md" in s and "references/audit.md" in s
    assert s.count("risk-assessor") <= 1, "step 11 names the risk-assessor more than once"
    for match in re.finditer(r"risk-assessor", s):
        before = s[max(0, match.start() - 120): match.start()]
        assert "For High" in before, f"step 11 names the risk-assessor outside a High clause: {before!r}"


def test_mnc3_closed_by_the_work_still_counts() -> None:
    """MNC3: a control the work adds, with a test that fails without it, is Closed."""
    s = flat(text(RISK))
    assert "A risk the work itself closes, with a control you can point to in the code and a test that fails without it" in s
    assert "is recorded as **Closed** with that test, and doesn't set the class" in s


def test_mnc4_plan_class_rise_stops_for_the_owner() -> None:
    """MNC4: step 9 stops for the owner when the plan's class is higher than triage."""
    assert "If the class is higher than triage recorded, stop for the owner on the High risks before review." in flat(text(PLANS))


def test_mnc5_plan_reviewer_rejects_missing_register_or_undecided_high() -> None:
    """MNC5: the plan reviewer rejects a missing register or a High row with no owner decision."""
    s = flat(text(PROMPT))
    assert "Reject if it is missing, or if a High risk in it has no owner decision recorded." in s


def test_mnc6_plan_with_no_spec_gets_a_full_assessment() -> None:
    """MNC6: step 9 gives the assessor the spec's path or "none"."""
    assert 'the spec\'s path or "none"' in text(PLANS)


def test_mnc8_rise_to_high_does_not_wait_for_the_owner() -> None:
    """MNC8: when a Medium spec rises to High, the review goes on without waiting."""
    s = flat(section(AUDIT, "## When the class rises to High"))
    assert "doesn't wait for the owner" in s
    assert "the owner then answers against an audited spec" in s


def test_mnc9_code_review_escalation_stops_the_merge() -> None:
    """MNC9: a diff above its triaged class is a Critical escalation that stops the merge."""
    assert "**Risk escalation: triaged <class>, diff is <class>**" in text(REVIEWER)
    assert "stops the merge until the owner" in flat(text(REVIEW))
