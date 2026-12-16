"""Contract tests: the Opus plus Sonnet spec audit pair is a trial, not the default (#162 D11, Task 8).

The issue's Audit rule item 1: trial the pair on the first runs, and keep it only if it finds blocking
issues one model alone misses. So `opus` stays the audit's model, the second auditor is a marked trial,
each finding records the models that raised it, and the text says what decides whether the pair stays.
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "skills/specifying-work-items"


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def trial() -> str:
    audit = flat(SKILL / "references/audit.md")
    return audit.split("**Trial: an Opus and Sonnet pair (#162).**", 1)[1].split(" ## ", 1)[0]


def test_opus_stays_the_audit_model() -> None:
    audit = flat(SKILL / "references/audit.md")
    assert ("dispatch the `resistance-engine:auditor` agent with the Agent tool, setting `model` from the recorded "
            "class: `opus` for Medium and High") in audit
    assert "then a new audit on `opus` (`--risk-class high`)" in audit


def test_the_trial_adds_a_second_auditor_with_the_same_inputs() -> None:
    text = trial()
    assert "a second `auditor` beside the `opus` one, until the owner ends the trial" in text
    assert "the same inputs, `model: sonnet` (`opus` when the first auditor's is `sonnet`), dispatched in the same message" in text
    assert "wherever this file dispatches the auditor, amendments and a rise to High included" in text


def test_the_pair_is_still_one_round() -> None:
    text = trial()
    assert "The pair is still one round: a blocking finding from either goes back as above" in text
    assert "each auditor confirms the fixes to its own findings" in text
    assert "The entry is `APPROVED` only when both auditors approve" in text


def test_each_finding_records_the_models_that_raised_it() -> None:
    text = trial()
    assert "Log the pair's round as one entry with `--reviewer-model opus+sonnet`" in text
    assert "`--finding <severity>:<kind>:<models>:<text>`" in text
    assert "`<models>` is `opus`, `sonnet` or `opus+sonnet`" in text
    assert "the same gap in other words counts for both" in text
    assert "Log a confirmation as round 2 in the same form." in text


def test_the_text_says_what_decides_whether_the_pair_stays() -> None:
    text = trial()
    assert "**What decides it:**" in text
    assert ("After ten paired audits, the pair stays only if the `sonnet` auditor raised a blocking finding the "
            "`opus` one missed") in text
    assert "otherwise the trial ends and the spec audit goes back to `opus` alone. The owner decides." in text
    assert "`gather.py` counts" in text


def test_the_skill_step_names_the_trial() -> None:
    assert "with the trial's second auditor (`references/audit.md`)" in flat(SKILL / "SKILL.md")


def test_triage_marks_the_pair_as_a_trial() -> None:
    triage = flat(REPO / "skills/triaging-work/SKILL.md").split("## Reviewer models", 1)[1].split(" ## ", 1)[0]
    assert "| Spec audit (`auditor`) | no spec | `opus` | `opus` |" in triage
    assert ("The spec audit pair (`opus` with a `sonnet` auditor beside it) is a trial, not a default: "
            "`specifying-work-items`' `audit.md` says what decides whether it stays.") in triage


def test_the_design_record_names_the_trial() -> None:
    design = flat(REPO / "docs/design/skill-architecture.md")
    assert "Opus for the work-item spec, with a Sonnet auditor beside it as a trial (#162 D11)" in design
