"""Phase sessions (#63): what must not change, and where each phase session's run record is written.

The spec is docs/specs/2026-12-20-63-phase-per-session.md; the design is docs/plans/2026-12-22-63-phase-per-session.md.
The MNC tests were written against the text before any #63 edit. Later tasks add a phase-session condition to `build`
step 1, `design` steps 1, 4 and 5, and a first paragraph to "Amending an approved spec", so the routing tests read the
bullet or step they pin and check its phrases; the steps nothing in #63 edits are frozen whole.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"


def text(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def flat(s: str) -> str:
    return " ".join(s.split())


def section(body: str, heading: str) -> str:
    """The markdown under `heading`, up to the next heading of its level or higher."""
    level = len(heading) - len(heading.lstrip("#"))
    rest = body[body.index(heading + "\n") + len(heading):]
    end = re.search(rf"\n#{{1,{level}}} ", rest)
    return rest[: end.start()] if end else rest


def step(body: str, number: int) -> str:
    """Top-level numbered step `number` of `body`, up to the next step or heading."""
    start = re.search(rf"(?m)^{number}\. ", body)
    assert start, f"no step {number}"
    rest = body[start.start():]
    end = re.search(rf"(?m)^(?:{number + 1}\. |#)", rest[1:])
    return rest[: end.start() + 1] if end else rest


def bullets(block: str) -> list[str]:
    """The `- ` bullets of a step, each joined onto one line."""
    return [flat(b) for b in re.split(r"\n\s*- ", "\n" + block)[1:]]


def bullet(block: str, *phrases: str) -> str:
    found = [b for b in bullets(block) if all(p in b for p in phrases)]
    assert len(found) == 1, f"expected one bullet with {phrases}, found {len(found)}"
    return found[0]


def digest(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


BUILD_STEPS = section(text("build"), "## Steps")
DESIGN_STEPS = section(text("design"), "## Steps")
AMENDING = section(text("specifying-work-items"), "## Amending an approved spec")


def test_mnc1_build_step_1_routes_a_medium_or_high_work_item_to_design() -> None:
    route = bullet(step(BUILD_STEPS, 1), "**work item** that is Medium or High")
    assert "**Feature**" in route
    assert "load `resistance-engine:design`, and stop here" in route
    assert "Come back with the approved spec." in route
    high = bullet(step(BUILD_STEPS, 1), "**High at any size**")
    assert "load `resistance-engine:design`" in high


def test_mnc1_design_step_5_loads_build() -> None:
    hand_off = flat(step(DESIGN_STEPS, 5))
    assert hand_off.startswith("5. **Hand off.**")
    assert "Put the triage line in the spec header." in hand_off
    assert "load `resistance-engine:build` for the work item" in hand_off
    assert "A High spec goes to `build` only once the owner has approved it." in hand_off


def test_mnc3_build_step_1_sends_trivial_work_that_is_not_high_to_step_4() -> None:
    route = bullet(step(BUILD_STEPS, 1), "**Trivial**")
    assert "**Trivial** and not High: go to step 4." in route


# Frozen on 15175c9, before any #63 edit: no #63 task changes build steps 4 to 7.
BUILD_STEPS_4_TO_7 = "d474c5997ae8dc8b8c715f29630bcd5d4f0e0d20289e28290d9463ad3395723b"


def test_mnc3_build_steps_4_to_7_are_unchanged() -> None:
    steps = "".join(step(BUILD_STEPS, n) for n in (4, 5, 6, 7))
    assert steps.startswith("4. **Make the change (Trivial).**") and "7. **Ship.**" in steps
    assert digest(steps) == BUILD_STEPS_4_TO_7, "build steps 4-7 changed: #63 MNC3 freezes them"


def test_mnc2_amendment_step_1_adds_a_decision_log_row() -> None:
    first = flat(step(AMENDING, 1))
    assert "Then add a row to `## Decision log` for the change." in first
    assert "names the old one under **Supersedes**; the old row stays as it was" in first
    assert "set the header's status to say the spec is amended and waits for sign-off" in first


def test_mnc2_amendment_step_2_checks_and_audits_the_amendment() -> None:
    second = flat(step(AMENDING, 2))
    assert second.index("scripts/check-spec.py") < second.index("Then audit the amendment")
    assert "the self-review fork" in second and "and then the `auditor` at the class's model" in second
    assert "For High, run the `risk-assessor` on it before its self-review" in second
    assert '`--reason "amendment D<n>"`' in second


def test_mnc2_amendment_step_3_waits_for_the_owners_sign_off() -> None:
    third = flat(step(AMENDING, 3))
    assert "Ask the owner to sign off the amended spec, with the new rows and the audit verdict" in third
    assert "for High, with a new `[SPEC-APPROVED]` on the amended spec" in third
    assert "This holds at every class" in third
    assert "The owner having decided the change isn't the sign-off" in third
    assert "Planning on the amended sections waits for it." in third


# Frozen on 15175c9, before any #63 edit: Task 6 adds a first paragraph above step 1 and leaves the steps alone.
AMENDMENT_STEPS = "809eaadd6cf1c19ffaf44a12a3a34a0e602c7bd37d7a82feec78b884107b4afd"


def test_mnc2_amendment_steps_1_to_3_are_unchanged() -> None:
    steps = "".join(step(AMENDING, n) for n in (1, 2, 3))
    assert digest(steps) == AMENDMENT_STEPS, "amendment steps 1-3 changed: #63 MNC2 freezes them"
