"""Contract tests: the Opus plus Sonnet spec audit pair is a trial, not the default (#162 D11, Task 8).

The issue's Audit rule item 1: trial the pair on the first runs, and keep it only if it finds blocking
issues one model alone misses. So `opus` stays the audit's model, the second auditor is a marked trial,
each finding records the models that raised it, and the text says what decides whether the pair stays.
"""
from __future__ import annotations

import re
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
    assert "each auditor confirms the fixes to its own findings; a finding both raised is confirmed by the first auditor" in text
    # G5: "only when both approve" left the gate stuck when one auditor's blocking findings were all known issues.
    assert ("The entry is `APPROVED` when every blocking finding left from either auditor is a known issue (`K<n>`), "
            "as above.") in text
    assert "only when both auditors approve" not in text


def test_the_orchestrator_merges_the_two_reports() -> None:
    text = trial()
    assert ("You merge the two reports. A gap counts for each model that raised it, at any severity, and is logged at "
            "the higher one; when you can't tell whether two findings are the same gap, log them as two.") in text


def test_each_finding_records_the_models_that_raised_it() -> None:
    text = trial()
    assert "Log the pair's round as one entry with `--reviewer-model <first>+<second>` (`opus+sonnet` when the first is `opus`)" in text
    assert "`--finding <severity>:<kind>:<models>:<text>`" in text
    assert "`<models>` is one model's name or both joined by `+`" in text
    assert "use the aliases (`opus`, `sonnet`), never model ids, so the counts don't split" in text
    assert "Log a confirmation as round 2 in the same form, each finding naming the model that confirmed it." in text


KEEP_RULE = (
    "- **What decides it:** any second auditor finds gaps the first missed, Opus included, so one unique find shows "
    "that a second look helps, not that Sonnet does. `running-retrospectives`' `gather.py --all` counts the pair's "
    "first-round audits, amendments left out, and the blocking findings each model alone raised. After ten paired "
    "audits the owner reviews each blocking finding only `sonnet` raised. The pair stays if at least two were real "
    "gaps, not judgement calls, that would otherwise have surfaced only later, as an amendment, a checkpoint finding "
    "or a code review finding; otherwise the spec audit goes back to `opus` alone. The owner's verdict on each of "
    "those findings is recorded with the decision."
)


def test_the_text_says_what_decides_whether_the_pair_stays() -> None:
    text = trial()
    assert "**What decides it:**" in text
    # #162 D11, reversed 2026-12-16 (owner): one unique Sonnet find is too easy to pass, since any second auditor
    # finds gaps the first missed. The owner judges Sonnet's unique blocking findings; two real ones keep the pair.
    assert "the pair stays only if" not in text and "one missed" not in text
    assert ("any second auditor finds gaps the first missed, Opus included, so one unique find shows that a second "
            "look helps, not that Sonnet does.") in text
    assert "After ten paired audits the owner reviews each blocking finding only `sonnet` raised." in text
    assert ("The pair stays if at least two were real gaps, not judgement calls, that would otherwise have surfaced "
            "only later, as an amendment, a checkpoint finding or a code review finding; otherwise the spec audit "
            "goes back to `opus` alone.") in text
    assert "The owner's verdict on each of those findings is recorded with the decision." in text
    # G8: the whole bullet is pinned, so no second, looser keep rule can be appended to it.
    lines = [line for line in (SKILL / "references/audit.md").read_text(encoding="utf-8").splitlines() if line.strip()]
    at = next(i for i, line in enumerate(lines) if line.startswith("- **What decides it:**"))
    assert lines[at] == KEEP_RULE, lines[at]
    # G8 round 2: the keep rule ends the trial block, so no looser rule can follow it.
    assert lines[at + 1] == "## Auditing an amendment", lines[at + 1]
    assert "`gather.py --all` counts the pair's first-round audits, amendments left out," in text  # code review, Task 8
    # G5 (T4, T9): no second rule for when the pair stays, and nothing has Sonnet replace Opus.
    assert text.count("stays") == 1, text
    assert not re.search(r"replac|instead of|in place of", text, re.I)


def test_the_skill_step_names_the_trial() -> None:
    assert "with the trial's second auditor (`references/audit.md`)" in flat(SKILL / "SKILL.md")


def test_triage_marks_the_pair_as_a_trial() -> None:
    triage = flat(REPO / "skills/triaging-work/SKILL.md").split("## Reviewer models", 1)[1].split(" ## ", 1)[0]
    # Task 11: the table itself names the trial, and points to where the skill defines it.
    trial_cell = "`opus` with a `sonnet` auditor beside it (trial)"
    assert f"| Spec audit (`auditor`) | no spec | {trial_cell} | {trial_cell} |" in triage
    assert ("The spec audit pair (`opus` with a `sonnet` auditor beside it) runs on every work-item spec audit as a "
            "trial, not a new default: `opus` stays the audit's model, and `specifying-work-items`' "
            "`references/audit.md` defines the trial and what decides whether the pair stays.") in triage


def test_configure_names_the_trial_without_a_key() -> None:
    # Task 11: configure describes the pair; no key sets or ends the trial (the owner decides).
    import json
    configure = flat(REPO / "skills/configure/SKILL.md")
    # Task 11 code review: the clause ends the cell, so no later text can name a key that ends the trial.
    assert ("the work-item spec audit also runs a `sonnet` auditor beside `opus` as a trial that no key sets "
            "(`specifying-work-items`' `references/audit.md`) |") in configure
    schema = json.loads((REPO / "skills/configure/schema.json").read_text(encoding="utf-8"))
    models = schema["keys"]["reviewer_models"]
    assert ("The work-item spec audit also runs a `sonnet` auditor beside `opus` as a trial "
            "(specifying-work-items' references/audit.md); no key sets or ends it.") in models["description"]
    assert set(models["properties"]) == {"low", "medium", "high"}, models["properties"]  # code review: any name
    assert not any("trial" in k or "pair" in k for k in schema["keys"])
    # Task 11 code review round 2 (M9, M10): no text names a reviewer_models key beyond the three classes.
    for path in ("README.md", "skills/configure/SKILL.md", "skills/configure/schema.json"):
        named = set(re.findall(r"reviewer_models\.(\w+)", (REPO / path).read_text(encoding="utf-8")))
        assert named <= {"low", "medium", "high"}, (path, named)


def test_the_e10_grader_wants_the_trial_auditor_and_goes_when_it_ends() -> None:
    grader = (REPO / "evals/e10-high-spec/graders/sonnet-auditor-in-pair.md").read_text(encoding="utf-8")
    assert grader.rstrip().endswith('"model": ?"sonnet"')
    assert '"subagent_type": ?"(?:resistance-engine:)?auditor"' in grader
    readme = (REPO / "evals/README.md").read_text(encoding="utf-8")
    assert "sonnet-auditor-in-pair (remove it when the #162 audit pair trial ends)" in readme


def test_the_design_record_names_the_trial() -> None:
    design = flat(REPO / "docs/design/skill-architecture.md")
    assert "Opus for the work-item spec, with a Sonnet auditor beside it as a trial (#162 D11)" in design
