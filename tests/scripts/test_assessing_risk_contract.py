"""Contract tests for the assessing-risk skill and the stages that load it (#51)."""

import re
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path("skills/assessing-risk")
SKILL = SKILL_DIR / "SKILL.md"
CHECKER = Path("skills/writing-skills/scripts/check-skill.py")

LENSES = [
    "security",
    "privacy",
    "ai-and-model",
    "data-integrity",
    "external-contracts",
    "availability-and-cost",
    "supply-chain",
    "deployment-and-operations",
    "correctness",
    "test-integrity",
    "agent-actions",
]


def _text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_checker_passes_strict() -> None:
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--strict", str(SKILL_DIR)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_skill_is_model_only_and_stays_loadable() -> None:
    front = _text(SKILL).split("---")[1]
    assert "user-invocable: false" in front
    assert "disable-model-invocation" not in front


def test_every_lens_is_linked_once_from_the_lens_table() -> None:
    text = _text(SKILL)
    for lens in LENSES:
        assert (SKILL_DIR / "lenses" / f"{lens}.md").exists(), lens
        assert text.count(f"(lenses/{lens}.md)") == 1, lens
    on_disk = {p.stem for p in (SKILL_DIR / "lenses").glob("*.md")}
    assert on_disk == set(LENSES)


def test_each_lens_says_when_it_is_high() -> None:
    for lens in LENSES:
        assert "## High when" in _text(SKILL_DIR / "lenses" / f"{lens}.md"), lens


def test_classes_and_their_actions() -> None:
    text = _text(SKILL)
    assert "| **Low** |" in text and "Decide. Log it" in text
    assert "| **Medium** |" in text and "*applied unless you object*" in text
    assert "| **High** |" in text and "Stop and ask the owner" in text
    assert "no merge, deploy, migration run, message sent or data deleted" in text


def test_assumption_log_and_register_fields() -> None:
    text = _text(SKILL)
    for field in ("`id`", "Assumption", "Class", "Evidence", "Undo", "Risk", "Lens", "Impact × likelihood", "Mitigation"):
        assert re.search(rf"^\| {re.escape(field)} \|", text, re.M), field


def test_scoring_floors_and_highest_wins() -> None:
    text = _text(SKILL)
    assert "**Score = impact × likelihood.** 1–2 is **Low**, 3–4 is **Medium**, 6–9 is **High**, with two adjustments:" in text
    assert "**Floors.**" in text
    assert "An impact-2 risk is at most **Medium**" in text
    assert "An impact-3 risk is **High** whatever its likelihood." in text
    assert "When you are unsure between two impacts or two likelihoods, use the higher one." in text
    assert "is recorded as **Closed** with that test, and doesn't set the class" in text
    assert "anything that could lose or corrupt data, whether the data is stored already or should have been" in text
    assert "**The class of the whole change is the highest class of any risk in it.**" in text
    assert "### Commonly missed by AI" in text
    assert "(why.md)" in text


def test_wording_changes_are_not_contract_breaks() -> None:
    lens = _text(SKILL_DIR / "lenses" / "external-contracts.md")
    assert "That a client outside the repo might exist is not by itself a reason to score it High" in lens
    assert "a breaking change to an external contract" in _text(SKILL)


def test_plan_stage_assessment_is_wired() -> None:
    assert not (SKILL_DIR / "assessor-prompt.md").exists()
    assert "resistance-engine:risk-assessor" in _text(SKILL)
    assert Path("agents/risk-assessor.md").exists()
    plans = _text("skills/writing-plans/SKILL.md")
    assert "assess the written plan's risk before any review" in plans
    assert "resistance-engine:risk-assessor" in plans
    assert "## Risk register" in _text("skills/writing-plans/scripts/check-plan.py")  # #144: was the alignment rubric
    assert "This runs on every change, with or without a plan." in _text("skills/reviewing-code/code-reviewer.md")


def test_specifying_work_items_blocks_only_on_high() -> None:
    text = _text("skills/specifying-work-items/SKILL.md")
    assert "resistance-engine:assessing-risk" in text
    assert "Only High UNVERIFIED assumptions block" in text
    assert "UNVERIFIED (blocking)" not in text
    assert "CIA is mandatory. Always." not in text
    standards = _text("skills/specifying-work-items/references/standards.md")
    assert "Every list/retrieval operation must paginate" not in standards
    assert "resistance-engine:assessing-risk" in standards


def test_writing_plans_records_risk() -> None:
    text = _text("skills/writing-plans/SKILL.md")
    assert "**Risk:** [Low | Medium | High]" in text
    assert "resistance-engine:assessing-risk" in text


def test_code_review_reclassifies_from_the_diff() -> None:
    request = _text("skills/reviewing-code/SKILL.md")
    reviewer = _text("skills/reviewing-code/code-reviewer.md")
    assert "`{TRIAGED_RISK}`" in request
    assert "{TRIAGED_RISK}" in reviewer
    assert "resistance-engine:assessing-risk" in reviewer
    assert "Risk escalation: triaged <class>, diff is <class>" in reviewer


TRIAGE = Path("skills/triaging-work/SKILL.md")


def test_triaging_work_checker_passes_and_is_model_only() -> None:
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--strict", str(TRIAGE.parent)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    front = _text(TRIAGE).split("---")[1]
    assert "user-invocable: false" in front
    assert "disable-model-invocation" not in front


def test_triage_loads_assessing_risk_and_records_the_tier() -> None:
    text = _text(TRIAGE)
    assert "resistance-engine:assessing-risk" in text
    assert "`Triage: Small. Risk: Medium. Lenses: external-contracts. Starts at: writing-plans.`" in text
    assert "the class wins" in text


def test_gates_table_rows() -> None:
    text = _text(TRIAGE)
    for row in ("| Spec |", "| Owner |", "| Spec review |", "| Plan |", "| Plan review |", "| Tests |", "| Code review |", "| Survivability |"):
        assert row in text, row
    assert "Code review runs on every change, whatever its tier" in text


def test_stages_honour_the_recorded_class() -> None:
    spec = _text("skills/specifying-work-items/SKILL.md")
    assert "by the risk class recorded at triage" in spec
    workflow = _text("skills/specifying-work-items/references/audit.md")
    assert "`opus` for Medium and High" in workflow  # #119: Medium spec audits moved to Opus
    assert "When the class rises to High" in workflow
    assert "Not when triage recorded the work as Low risk" in _text("skills/survivability/SKILL.md")
    for f in ("skills/executing-plans/SKILL.md",):
        assert "unless triage recorded the work as Low risk" in _text(f), f


# --- #97 (#47 step 10 D7): a plan with no spec carries its Medium decisions ---------------------

def test_triage_keeps_a_medium_planning_decision_in_the_plan() -> None:
    text = _text(TRIAGE)
    rule = text.split("**Decisions found while planning.**", 1)[1].split("\n3. ", 1)[0]
    assert "handled by its *Open decisions and assumptions* rule" in rule  # writing-plans' rule, not a second copy
    assert "the work stays in `build` unless that rule sends it back to `design`" in rule
    assert "Medium one" not in rule and "High one" not in rule  # the split itself lives in writing-plans only
    assert "A Low plan with a Medium assumption becomes Medium" in rule and "without moving to `design`" in rule
    assert "the exception in step 2: the plan's `## Assumptions` carries it" in text.split("## Re-triage", 1)[1]
    owner = next(line for line in text.splitlines() if line.startswith("| Owner |"))
    assert "the plan's `## Assumptions`" in owner
    spec = next(line for line in text.splitlines() if line.startswith("| Spec |"))
    assert "not when they surface while planning with no spec: step 2" in spec


def test_assessing_risk_puts_a_no_spec_log_in_the_plans_assumptions() -> None:
    text = _text(SKILL)
    undo = next(line for line in text.splitlines() if line.startswith("| Undo |"))
    assert "**If it changes** column carries it" in undo
    where = text.split("In a spec, the log is", 1)[1].split("\n", 1)[0]  # #162 D24
    assert "the log is the plan's `## Assumptions` table (`writing-plans`)" in where
    assert "`ship` copies into the PR body" in where
    assert "With no plan either (a Trivial change)" in where


def test_writing_plans_still_holds_the_rule_both_point_to() -> None:
    section = _text("skills/writing-plans/SKILL.md").split("## Open decisions and assumptions", 1)[1]
    assert "with no spec, the work goes back to `design`" in section
    assert "Medium ones are listed for the owner as *applied unless you object*" in section


def test_security_threat_model_is_split_between_intent_and_design() -> None:
    # #162 D5, D16: sized to the attacker; the spec holds attacker, controls and gaps, the design each gap's
    # control and test.
    depth = " ".join(_text(SKILL_DIR / "lenses" / "security.md").split("## Depth", 1)[1].split("\n## ", 1)[0].split())
    assert "For High, write a threat model sized to the attacker." in depth
    # Checkpoint G4: D5 and D16 keep a gap per pillar; the design half has a home with no plan.
    # Code review: a Medium spec raised to High at plan time keeps the threat model's intent half in the plan.
    # #162 D24 (owner, 2026-12-16): the spec keeps the attacker and what must never happen; the controls in place
    # and the gaps they leave move to the design with each gap's control and test.
    assert ("The spec (with no spec, or when the class rose to High after the spec was approved, the plan; with no plan, "
            "the PR) says who the attacker is, with what access, and what must never happen") in depth
    assert ("the design (the plan; with no plan, the PR) names the controls already in place, the gap each of "
            "confidentiality, integrity and availability is left with (or \"none\"), and gives each gap the control "
            "that closes it (file and symbol) and the test that proves it") in depth
    spec_half = depth.split("the design (the plan;", 1)[0]
    assert "controls already in place" not in spec_half and "confidentiality" not in spec_half
    # Code review, Task 10: the spec's half gains no controls or gaps in any wording.
    for word in ("control", "gap", "pillar", "mechanism"):
        assert word not in spec_half.lower(), word
    assert "a control you expect but can't find is a finding" in depth


def test_retriage_a_planned_high_design_decision_is_signed_off_in_the_design() -> None:
    # #162 D17: the owner's sign-off in the design is the High gate; only a behaviour change amends the spec.
    retriage = " ".join(_text("skills/triaging-work/SKILL.md").split("## Re-triage", 1)[1].split("\n## ", 1)[0].split())
    assert ("A High decision found while planning a change that has a spec, that can't be undone cheaply, accepts a "
            "risk or binds other work "
            "is signed off by the owner in the design, and the plan's **Risk** line rises to High") in retriage
    assert "only a decision that changes behaviour goes back to the spec as an amendment" in retriage


def test_specifying_row_assesses_the_intent() -> None:
    # #162 D1: the spec is the intent; the design is the plan's.
    row = next(line for line in _text(SKILL).splitlines() if line.startswith("| Specifying |"))
    assert row.startswith("| Specifying | Each assumption and the intent |")


def _section(path: str | Path, heading: str) -> str:
    return " ".join(_text(path).split(f"## {heading}", 1)[1].split("\n## ", 1)[0].split())


def test_security_high_depth_keeps_every_obligation_beside_the_threat_model() -> None:
    # #162 D16 changed only the threat model's shape; the rest of the High paragraph is unchanged.
    depth = _section(SKILL_DIR / "lenses" / "security.md", "Depth")
    paragraphs = [p.strip() for p in _text(SKILL_DIR / "lenses" / "security.md").split("## Depth", 1)[1]
                  .split("\n## ", 1)[0].split("\n\n") if p.strip()]
    assert [p.split(",", 1)[0] for p in paragraphs] == ["For Low and Medium", "For High"]  # no third depth
    assert "Name a control only if you found it in the code; a control you expect but can't find is a finding." in depth
    assert ("When untrusted input reaches an interpreter, the plan needs a trust-boundary table "
            "(`resistance-engine:writing-plans` has its shape).") in depth
    assert "For a High diff, also run Claude Code's `security-review` skill where available." in depth
    high = paragraphs[1]
    assert len(re.split(r"(?<=\.)\s+(?=[A-Z])", " ".join(high.split()))) == 5  # nothing appended


def test_retriage_keeps_the_higher_class_gates_and_the_owner_for_a_move_down() -> None:
    retriage = _section("skills/triaging-work/SKILL.md", "Re-triage")
    assert ("When a later stage finds the class is higher (a spec assumption turns out High, a plan touches a "
            "`RISK.md` path, the reviewer escalates from the diff), update the record and apply the higher class's "
            "gates from that point: write the spec or threat model the new class needs before the work continues."
            ) in retriage
    assert ("only a decision that changes behaviour goes back to the spec as an amendment "
            "(`writing-plans`, \"Open decisions and assumptions\"). Moving a tier down needs the owner's agreement, "
            "since the higher tier's gates were the guard against a misread.") in retriage
    for escape in ("skip", "waive", "optional", "unless"):
        assert escape not in retriage.split("A repo can raise the floor", 1)[0], escape


def test_assessing_risk_high_depth_still_runs_security_review() -> None:
    depth = next(line for line in _text(SKILL).splitlines() if line.startswith("Depth follows the class."))
    assert ("For High, write the full analysis the lens asks for (for the security lens, a threat model), and for a "
            "High diff under the security lens also run Claude Code's `security-review` skill where available.") in depth


def test_retriage_puts_the_new_threat_model_in_the_design() -> None:
    # Code review of #162: D17's sign-off in the design carries the threat model the raised class needs.
    retriage = " ".join(_text("skills/triaging-work/SKILL.md").split("## Re-triage", 1)[1].split("\n## ", 1)[0].split())
    assert "rises to High, with the threat model the new class needs in the design;" in retriage
