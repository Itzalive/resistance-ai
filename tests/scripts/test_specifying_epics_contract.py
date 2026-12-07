"""specifying-epics after the split (#47 step 10, B2; design §9 `specifying-epics`, #16).

Pins where the moved rules live: each reference is loaded at a numbered checklist step with its condition, the
section halt is High only, every epic carries its risk assessment and threat surface whatever the class (owner,
2026-12-06), and the sections the split dropped stay gone.
"""
from __future__ import annotations

from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "specifying-epics"
REFS = SKILL / "references"


def _skill() -> str:
    return (SKILL / "SKILL.md").read_text(encoding="utf-8")


def _section_text(text: str, heading: str) -> str:
    marker = f"## {heading}\n"
    rest = text[text.index(marker) + len(marker):]
    end = rest.find("\n## ")
    return rest if end == -1 else rest[:end]


def _steps() -> dict[str, str]:
    steps: dict[str, str] = {}
    current = None
    for line in _section_text(_skill(), "Checklist").splitlines():
        head = line.split(" ", 1)[0]
        if head[:-1].isdigit() and head.endswith("."):
            current = head
            steps[current] = line
        elif current and line.startswith(" "):
            steps[current] += " " + line.strip()
    return steps


# Each conditional reference is loaded at a numbered step, with its condition, so the condition survives
# compaction (design §9).
CONDITIONAL_REFERENCES = {
    "standards.md": ("2.", "ambiguity is exposed"),
    "epic-template.md": ("7.", "Write the epic spec"),
    "self-review.md": ("8.", "After a written epic spec exists"),
    "audit.md": ("8.", "auditor"),
}


def test_each_reference_is_loaded_at_its_step_with_its_condition() -> None:
    steps = _steps()
    for name, (step, condition) in CONDITIONAL_REFERENCES.items():
        assert (REFS / name).is_file(), name
        assert f"](references/{name})" in steps[step], name
        assert condition in steps[step], name


def test_high_reads_the_template_once_the_assumptions_surface_is_approved() -> None:
    # The sections presented one at a time at High are the template's, so it loads at step 6 too (self-check).
    step = _steps()["6."]
    assert "after the assumptions surface is approved, read [`references/epic-template.md`]" in step


def test_review_halves_name_the_manifest_and_rubric_at_step_8() -> None:
    step = _steps()["8."]
    for name in ("EPIC_REVIEW_MANIFEST.md", "EPIC_RUBRIC.md"):
        assert f"](references/{name})" in step, name


def test_standards_also_load_before_the_epic_is_written() -> None:
    step = _steps()["7."]
    assert "](references/standards.md)" in step and "if step 2 didn't load it" in step


def test_every_reference_is_linked_from_skill_md_and_none_links_another() -> None:
    skill = _skill()
    for ref in REFS.glob("*.md"):
        assert f"](references/{ref.name})" in skill, ref.name
        text = ref.read_text(encoding="utf-8")
        for other in REFS.glob("*.md"):
            assert f"]({other.name})" not in text and f"](references/{other.name})" not in text, (ref.name, other.name)


def test_old_top_level_files_are_gone() -> None:
    for name in ("review-workflow.md", "EPIC_REVIEW_MANIFEST.md", "EPIC_RUBRIC.md", "EPIC_STANDARDS.md"):
        assert not (SKILL / name).exists(), name
    assert "EPIC_STANDARDS.md" not in _skill()


def test_review_checks_are_shared_by_the_fork_and_the_auditor() -> None:
    self_review = (REFS / "self-review.md").read_text(encoding="utf-8")
    audit = (REFS / "audit.md").read_text(encoding="utf-8")
    assert "`EPIC_REVIEW_MANIFEST.md` and `EPIC_RUBRIC.md` in this directory" in self_review
    assert "`EPIC_REVIEW_MANIFEST.md` and `EPIC_RUBRIC.md` (their paths in this directory)" in audit
    for name in ("EPIC_REVIEW_MANIFEST.md", "EPIC_RUBRIC.md"):
        assert (REFS / name).is_file(), name


def test_moved_files_resolve_skills_dir_one_level_down() -> None:
    for name in ("self-review.md", "audit.md"):
        text = (REFS / name).read_text(encoding="utf-8")
        assert "<skills-dir>/recording-runs/scripts/review-log.py" in text, name
        assert "`skills/` folder (two levels above this file)" in text, name
        assert "${CLAUDE_SKILL_DIR}" not in text, name  # substituted only in SKILL.md


def test_a_higher_risk_found_at_self_review_points_at_the_audit_rule() -> None:
    # "A higher risk" moved to audit.md, which loads after the self-review, so step 8 points at it.
    assert "**A higher risk:**" in (REFS / "audit.md").read_text(encoding="utf-8")
    assert "follow `audit.md`'s \"A higher risk\" at once" in _steps()["8."]


def test_section_halt_is_high_only() -> None:
    step = _steps()["6."]
    assert step.startswith("6. High: present epic spec sections one at a time.")
    assert "Halt after each section" in step
    assert "until the user explicitly approves it" in step
    assert "Low and Medium: write the whole epic in one pass" in step
    assert "High: before the epic body, return only `## Assumptions surface`" in step
    assert "acceptance criteria, or capabilities before the first approved section" in step


def test_moved_quick_reference_rules_are_in_step_3() -> None:
    step = _steps()["3."]
    assert "If a High ambiguity is unresolved, output blocking questions only." in step
    assert "Do not retrofit a product rationale around a predetermined solution." in step


def test_scope_additions_are_evaluated_as_shard_triggers() -> None:
    assert "Evaluate a scope addition made later the same way, as a potential shard trigger" in _steps()["5."]


def test_handoff_follows_the_source_of_truth_sync() -> None:
    step = _steps()["9."]
    assert "`## Source-of-Truth Sync`" in step and "`## Handoff`" in step


def test_template_carries_every_deliverable_section() -> None:
    template = (REFS / "epic-template.md").read_text(encoding="utf-8")
    for heading in ("**Problem statement**", "**User personas**", "**Value proposition**", "**User stories**",
                    "**Business rules**", "**Assumptions surface**", "**Constraints**", "**MoSCoW scope**",
                    "**Dependencies**", "**Success metrics**", "**Risks**", "**Future work (Downstream Product Cost)**",
                    "**Capabilities**", "**Threat surface (CIA — product level)**"):
        assert heading in template, heading
    assert "every epic AC in exactly one\n      capability" in template
    assert "Deliverable artifact:** the sections in [`references/epic-template.md`]" in _skill()


def test_every_epic_gets_a_risk_assessment_and_threat_surface_whatever_its_class() -> None:
    template = (REFS / "epic-template.md").read_text(encoding="utf-8")
    assert "the risk assessment every epic gets, whatever its class" in template
    assert "This section is mandatory in every epic spec, whatever the class." in template
    assert "for Low and Medium, one line per pillar; for High, each pillar in full" in template
    assert "\"security is an engineering concern\" is not an acceptable answer" in template


def test_decision_log_format() -> None:
    template = (REFS / "epic-template.md").read_text(encoding="utf-8")
    log = _section_text(template, "Decision log")
    assert ("| id | Decision | Alternatives rejected, and why | Decided by | "
            "Gates or thresholds it crosses, and what happens at each | Supersedes |") in log
    assert "Append-only" in log and "cite its assumption id" in log
    assert "the epic's `## Decision log`, in the template's format" in _skill()


def test_long_references_start_with_a_contents_list() -> None:
    for ref in REFS.glob("*.md"):
        lines = ref.read_text(encoding="utf-8").splitlines()
        if len(lines) > 100:
            assert any(line.startswith("Contents:") for line in lines[:20]), ref.name


def test_sections_dropped_by_the_split_stay_gone() -> None:
    skill = _skill()
    for heading in ("## When to Use", "## Quick Reference", "## Initial Gate", "## Anti-Pattern", "## Process Flow",
                    "## Product-Level CIA Threat Surface", "## Checklist Retrospective", "## Red Flags",
                    "## Common Mistakes", "## Common Rationalizations", "digraph"):
        assert heading not in skill, heading


def test_is_a_stage_the_explore_phase_loads() -> None:
    front = _skill().split("---", 2)[1]
    assert "name: specifying-epics" in front
    assert "Loaded by the explore phase" in front
    assert "user-invocable: false" in front


def test_gates_are_plain_rules_with_reasons() -> None:
    # Design §12: no HARD-GATE block, capitals or "no exceptions"; each gate keeps its reason.
    skill = _skill()
    for word in ("<HARD-GATE>", "**CRITICAL:**", "No exceptions", "Do NOT", "must NOT"):
        assert word not in skill, word
    assert "so each approval is of a section the user has read" in _steps()["6."]
    assert "because every spec looks complete to the person who wrote it" in _section_text(skill, "Core Premise")
    gate = _section_text(skill, "Core Premise")
    assert "**No architecture or implementation before the gate.**" in gate
    assert "or architecture makes them silently" in gate


def test_epics_path_is_configurable() -> None:
    # #16: the fork hard-coded its output path; it comes from the defaults file like specs_dir and plans_dir.
    overview = _section_text(_skill(), "Overview")
    assert "`<epics-dir>` is `epics_dir` in\n`.claude/resistance-engine.json`, else `docs/epics`" in overview


def test_only_high_unverified_assumptions_block() -> None:
    # #104: assumptions follow assessing-risk's log, like specifying-work-items step 7; Low and Medium carry a default.
    step = _steps()["4."]
    assert "assumption-log entry from `resistance-engine:assessing-risk`" in step
    assert "Only High UNVERIFIED assumptions block" in step
    assert "*applied unless you object*" in step
    assert "a Low or Medium ambiguity gets a default (step 4)" in _steps()["3."]
    skill = _skill()
    assert "UNVERIFIED (blocking)" not in skill
    assert "A High business rule without a clear owner" in _section_text(skill, "Core Premise")
    for name in ("epic-template.md", "standards.md", "EPIC_RUBRIC.md"):
        assert "UNVERIFIED (blocking)" not in (REFS / name).read_text(encoding="utf-8"), name


def test_review_checks_match_the_template() -> None:
    # #105: no check for a section the template doesn't have; CIA depth by class; item 11 and the decision log checked.
    manifest = (REFS / "EPIC_REVIEW_MANIFEST.md").read_text(encoding="utf-8")
    rubric = (REFS / "EPIC_RUBRIC.md").read_text(encoding="utf-8")
    for text in (manifest, rubric):
        assert "out-of-scope section" not in text
        assert "Won't Have" in text
        assert "At Low and Medium" in text
        assert "At High, does Confidentiality" in text or "At High, verify Confidentiality" in text
        assert "decision log" in text.lower() and "supersedes" in text
        assert "class and lenses from the triage line" in text
    assert "`Given / When / Then` form" in rubric
    assert "each criterion in `Given / When / Then` form" in (REFS / "epic-template.md").read_text(encoding="utf-8")
    assert "implementation-level threat models" in _section_text(_skill(), "Overview")


def test_circuit_breaker_logs_the_round_before_stopping() -> None:
    # G1 re-run on the branch (2026-12-07): three rejected audits, then a stop with no review-log entries.
    audit = (REFS / "audit.md").read_text(encoding="utf-8")
    assert "after three consecutive failed audits, log the third round, then stop" in audit
    assert "its log entry comes first" in audit
