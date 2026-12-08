from __future__ import annotations

from pathlib import Path


def _section_text(text: str, heading: str) -> str:
    marker = f"## {heading}\n"
    start = text.index(marker) + len(marker)
    rest = text[start:]
    next_heading = rest.find("\n## ")
    if next_heading == -1:
        return rest
    return rest[:next_heading]


def test_specifying_work_items_checklist_blocks_one_shot_designs() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    section = _section_text(skill_text, "Checklist")

    # #98: the first-reply stop is High only; it lives in step 9 with High's section approvals.
    step = _steps(skill_text)["9."]
    assert (
        "High: before the first approved section, output only `## Assumptions surface` or blockers, then stop."
        in step
    )
    assert (
        "Do not emit downstream sections such as goals, user stories, architecture, or implementation steps before the first approved section."
        in step
    )
    assert "Medium: write the spec in one pass with the defaults applied, with no first-reply stop and no section approvals;" in step


def test_specifying_work_items_overview_forbids_made_up_headings() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    common_mistakes = _section_text(skill_text, "Overview")

    assert (
        'Inventing headings such as "Rapid Spec Drafting", "Pressure-Test Protocol", or "Plan-Gate Protocol" is a common mistake.'
        in common_mistakes
    )


def test_specifying_work_items_fail_closed_forbids_draft_specs_under_ambiguity() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    section = _section_text(skill_text, "Fail-closed ambiguity")

    assert (
        "Do not output `Draft Spec`, `MVP`, or any proposed solution while a High-risk ambiguity remains unresolved."
        in section
    )
    assert "A Low or Medium ambiguity is not a blocker" in section


def test_specifying_work_items_checklist_limits_first_pass_inspection_scope() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    section = _section_text(skill_text, "Checklist")

    assert (
        "Before the first approved section (Medium: before the spec body, whose grounding subagent does the wide reading), inspect only the files needed to verify the currently exposed blockers, scope, or current-stage instructions."
        in section
    )


def test_specifying_work_items_initial_gate_blocks_full_outline() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    first_response = _steps(skill_text)["1."]

    # #98: the gate is by class, as in specifying-epics step 6 (#104's pattern).
    assert (
        "High: before the spec body, return only the current gate output: `## Assumptions surface` plus blockers or blocking questions (step 9)."
        in first_response
    )
    assert "Medium: with no High blocker, write the whole spec in one pass with its defaults (step 9)" in first_response
    assert "Do not emit downstream sections" not in first_response


def test_specifying_work_items_hard_gate_includes_vendor_no_implementation_line() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    assert (
        "Don't invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and its risk class's gate has passed."
        in skill_text
    )


def test_specifying_work_items_checklist_forbids_broad_first_pass_reads() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    verification = _section_text(skill_text, "Checklist")

    assert (
        "Until then, do not widen inspection to tests, scripts, repo guides, or historical design docs unless one is the direct source of truth for the claim being checked."
        in verification
    )


def test_specifying_work_items_checklist_forbids_experiment_history_first_pass() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    verification = _section_text(skill_text, "Checklist")

    assert (
        "Do not treat experiment reports, round logs, or investigation writeups as first-pass grounding unless the user explicitly asks for that history or a benchmark claim cannot be verified from live source."
        in verification
    )


def test_specifying_work_items_overview_does_not_keep_broad_standards_loader() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    overview = _section_text(skill_text, "Overview")

    assert "SPEC_STANDARDS.md" not in skill_text  # the standards file is references/standards.md
    assert (
        "- load [`references/standards.md`](references/standards.md) during `## Assumptions surface` for explicit early-risk signals; otherwise load it before drafting a spec body"
        in overview
    )


def test_specifying_work_items_is_a_stage_the_design_phase_loads() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")
    front = skill_text.split("---", 2)[1]

    assert "name: specifying-work-items" in front
    assert "Loaded by the design phase" in front
    assert "user-invocable: false" in front
    assert "You MUST use this before any creative work" not in front


def test_specifying_work_items_checklist_forbids_retrofitting_spec_around_existing_code() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    section = _section_text(skill_text, "Checklist")

    assert (
        "If implementation already exists before design, stop. Do not retrofit a minimal spec around the current solution."
        in section
    )


def test_specifying_work_items_initial_gate_allows_narrow_visual_offer() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    initial_gate = _section_text(skill_text, "Checklist")

    assert (
        "For clearly visual layout/mockup/comparison requests, you may send the standalone visual-companion offer before `## Assumptions surface`: its wording and rules are in [`references/visual.md`](references/visual.md); read only its `## The offer` section until the person accepts."
        in initial_gate
    )
    assert (
        "If the request already exposes security, privacy, permissions, data-sharing, source-of-truth, or approval blockers, skip the visual offer and start with `## Assumptions surface`."
        in initial_gate
    )


def test_specifying_work_items_initial_gate_sends_visual_offer_before_standards_for_clear_visual_requests() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    initial_gate = _section_text(skill_text, "Checklist")

    assert (
        "For clearly visual layout/mockup/comparison requests with no visible blocker, no external fetch/dependency assumption, and no untrusted-input ingestion, send the standalone visual-companion offer before loading `references/standards.md` or widening repository inspection."
        in initial_gate
    )


def test_specifying_work_items_visual_companion_preserves_gates() -> None:
    skill_text = Path("skills/specifying-work-items/references/visual.md").read_text(encoding="utf-8")

    visual_companion = _section_text(skill_text, "The offer")

    assert (
        "Some of what we're working on might be easier to explain if I can show it to you in a web browser."
        in visual_companion
    )
    assert (
        "Send this offer as its own message"
        in visual_companion
    )
    assert (
        "accepting the companion does not waive repository inspection, blocker handling, or section-approval gates."
        in visual_companion.lower()
    )


def test_specifying_work_items_overview_stages_companion_loading() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    assert "Load only the companion files needed for the current stage" in _section_text(skill_text, "Overview")
    assert (
        "- load [`references/standards.md`](references/standards.md) during `## Assumptions surface` for explicit early-risk signals; otherwise load it before drafting a spec body"
        in _section_text(skill_text, "Overview")
    )
    assert (
        "`SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` are required only after a written spec exists."
        in _section_text(skill_text, "Overview")
    )


def test_specifying_work_items_later_stage_review_workflow_moves_to_support_file() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    assert "Load [`references/self-review.md`](references/self-review.md) after a written spec exists" in skill_text
    assert Path("skills/specifying-work-items/references/self-review.md").exists()
    assert Path("skills/specifying-work-items/references/audit.md").exists()
    assert not Path("skills/specifying-work-items/review-workflow.md").exists()


def test_specifying_work_items_checklist_delays_standards_until_spec_body() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")

    checklist = _section_text(skill_text, "Checklist").replace("\n    ", " ")

    assert (
        "Ingest Standards: Load [`references/standards.md`](references/standards.md) during `## Assumptions surface` when the request already exposes auth, privacy, data-sharing, external fetches, new dependency assumptions, untrusted-input ingestion, or retention/storage concerns; otherwise load it before drafting a spec body."
        in checklist
    )


# Each conditional reference is loaded at a numbered step, with its condition, so the
# condition survives compaction (design §9).
REFS = Path("skills/specifying-work-items/references")
CONDITIONAL_REFERENCES = {
    "visual.md": ("1.", "clearly visual"),
    "standards.md": ("2.", "during `## Assumptions surface`"),
    "shards.md": ("3.", "names a feature"),
    "grounding.md": ("10.", "Before the body"),
    "spec-template.md": ("10.", "Write the spec using"),
    "self-review.md": ("11.", "After a written spec exists"),
    "audit.md": ("11.", "auditor"),
}


def _steps(skill_text: str) -> dict[str, str]:
    steps: dict[str, str] = {}
    current = None
    for line in _section_text(skill_text, "Checklist").splitlines():
        head = line.split(" ", 1)[0]
        if head[:-1].isdigit() and head.endswith("."):
            current = head
            steps[current] = line
        elif current and line.startswith(" "):
            steps[current] += " " + line.strip()
    return steps


def test_each_reference_is_loaded_at_its_step_with_its_condition() -> None:
    steps = _steps(Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8"))
    for name, (step, condition) in CONDITIONAL_REFERENCES.items():
        assert (REFS / name).is_file(), name
        assert f"](references/{name})" in steps[step], name
        assert condition in steps[step], name


def test_review_checks_are_shared_by_the_fork_and_the_auditor() -> None:
    assert "SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` in this directory" in (REFS / "self-review.md").read_text()
    assert "`SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` (their paths in this directory)" in (REFS / "audit.md").read_text()
    for name in ("SPEC_REVIEW_MANIFEST.md", "SPEC_RUBRIC.md"):
        assert (REFS / name).is_file(), name
        assert not Path(f"skills/specifying-work-items/{name}").exists(), name


def test_sections_dropped_by_the_split_stay_gone() -> None:
    skill_text = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")
    for heading in ("## When to Use", "## Quick Reference", "## Initial gate", "## Anti-Pattern", "## Process Flow",
                    "## Visual Companion", "## Checklist Retrospective", "## Red flags", "## Common Mistakes",
                    "## Common rationalizations", "digraph", "<HARD-GATE>"):
        assert heading not in skill_text, heading


# --- Decision log and spec template (#47 step 10, B1b, #10 Part A) -------------------------------------------------

EPIC_TEMPLATE = Path("skills/specifying-epics/references/epic-template.md")


def test_decision_log_is_the_epic_format_verbatim() -> None:
    # One format for the epic and the work-item decision log (#10 item 1, design §9 B2): the sections must match.
    spec_log = _section_text((REFS / "spec-template.md").read_text(encoding="utf-8"), "Decision log")
    epic_log = _section_text(EPIC_TEMPLATE.read_text(encoding="utf-8"), "Decision log")
    assert spec_log == epic_log
    assert ("| id | Decision | Alternatives rejected, and why | Decided by | "
            "Gates or thresholds it crosses, and what happens at each | Supersedes |") in spec_log
    assert "Append-only: a row is never edited or deleted." in spec_log


def test_template_holds_the_deliverable_sections_once() -> None:
    skill = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")
    template = (REFS / "spec-template.md").read_text(encoding="utf-8")
    for heading in ("**Human-readable main body**", "**Assumptions surface**", "**`## Risk`**",
                    "**Acceptance criteria in `Given / When / Then` form**", "**`## Must not change`**",
                    "**Future work (Downstream Cost)**",
                    "**Greenfield Exception:**", "## Supporting sections", "## Decision log"):
        assert heading in template, heading
        if not heading.startswith("##"):
            assert heading not in skill, heading  # moved, one copy
    assert "**Deliverable artifact:** the sections in [`references/spec-template.md`](references/spec-template.md)" in skill
    assert "cites its decision id (`D2`)" in template
    assert "4. **Decision log**" in _section_text(skill, "Deliverable artifact and workflow obligations")


def test_high_reads_the_template_once_the_assumptions_surface_is_approved() -> None:
    step = _steps(Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8"))["9."]
    assert "after the assumptions surface is approved, read [`references/spec-template.md`]" in step


def test_review_files_check_the_decision_log() -> None:
    # Each review file is read alone by the fork or the auditor, so each names the format's file and the rules.
    for name in ("SPEC_REVIEW_MANIFEST.md", "SPEC_RUBRIC.md"):
        text = (REFS / name).read_text(encoding="utf-8")
        assert "`## Decision log`" in text and "`spec-template.md`" in text, name
        assert "new row naming the" in text and "supersedes" in text, name
        assert "assumption id" in text, name


def test_amendment_path() -> None:
    # #10 Part A item 2: a post-approval change is a new decision row, a scoped audit and the owner's sign-off.
    section = " ".join(_section_text(Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8"),
                                     "Amending an approved spec").split())
    assert "A change to an earlier decision is a new row that names the old one under **Supersedes**" in section
    assert "the old row stays as it was" in section
    assert "Then audit the amendment, not the whole spec" in section
    assert '`--reason "amendment D<n>"`' in section
    assert "Ask the owner to sign off the amended spec" in section
    assert "The owner having decided the change isn't the sign-off" in section
    assert "Record the sign-off in the header's status" in section
    assert "Planning on the amended sections waits for it." in section
    assert "set the header's status to say the spec is amended and waits for sign-off" in section
    assert "check the amended sections and every section that cites a superseded id" in section
    assert "for High, with a new `[SPEC-APPROVED]` on the amended spec" in section
    assert "This holds at every class, unlike rule 6's Medium gate" in section
    assert "If the spec has no `## Decision log` (it predates the template), add one" in section
    for raiser in ("the owner", "a High open decision from `writing-plans`", "an executor's spec hole", "code review"):
        assert raiser in section, raiser
    # Low and Medium plan-time gaps stay in the plan (writing-plans "Open decisions and assumptions").
    assert "A Low or Medium gap found while planning stays in the plan's `## Assumptions`" in section


def test_trust_rules_name_every_place_they_apply() -> None:
    # #10 Part A item 3 (field report §8): readers of model-facing text, producers into model-facing blocks, parsers.
    template = " ".join((REFS / "spec-template.md").read_text(encoding="utf-8").split())
    assert "A trust rule (how untrusted text is handled" in template
    for name, text in (("spec-template.md", template),
                       ("SPEC_REVIEW_MANIFEST.md", " ".join((REFS / "SPEC_REVIEW_MANIFEST.md").read_text().split())),
                       ("SPEC_RUBRIC.md", " ".join((REFS / "SPEC_RUBRIC.md").read_text().split()))):
        assert "untrusted text into a model prompt" in text, name
        assert "into a block a model reads" in text, name
        assert "parser of that text" in text, name
        assert "place that interprets it (a query, a shell, a template, a file path)" in text, name


def test_only_high_constraints_block() -> None:
    # Workflow item 1 matches Core Premise rule 4 and step 7, as #104 did for specifying-epics (B1b self-check).
    obligations = _section_text(Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8"),
                                "Deliverable artifact and workflow obligations")
    assert "A High constraint without a proven\n   mechanism is a blocker (Core Premise rule 4)" in obligations
    assert "Any constraint without a proven" not in obligations


def test_must_not_change_section() -> None:
    # #113 (B1c): today's behaviour the change must keep, each criterion a test that passes before the change.
    template = " ".join((REFS / "spec-template.md").read_text(encoding="utf-8").split())
    assert "5. **`## Must not change`**" in template and "6. **Future work (Downstream Cost)**" in template
    assert "`MNC1`…`n`, in the acceptance criteria's `Given / When / Then` form" in template
    assert "one current behaviour each, with concrete values" in template
    assert "passes on today's code before anything changes" in template
    assert 'Required for Medium and High; work with no existing code to keep writes "None".' in template
    for name in ("SPEC_REVIEW_MANIFEST.md", "SPEC_RUBRIC.md"):
        text = " ".join((REFS / name).read_text(encoding="utf-8").split())
        assert "`## Must not change`" in text and "grounding report" in text and '"None"' in text, name
    manifest = " ".join((REFS / "SPEC_REVIEW_MANIFEST.md").read_text(encoding="utf-8").split())
    assert "(a criterion that today's code doesn't satisfy is a rejection)" in manifest
    rubric = " ".join((REFS / "SPEC_RUBRIC.md").read_text(encoding="utf-8").split())
    assert "that the grounding report confirms today's code has" in rubric
    assert "each must-not-change criterion as a claim about today's behaviour" in (REFS / "grounding.md").read_text()


def test_the_spec_check_runs_before_the_self_review_fork() -> None:
    # #114 (B1d): a no-model structure check, granted in the frontmatter and run at step 11 before the fork.
    skill = Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8")
    assert 'allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" *)' in skill
    step = " ".join(skill.split("\n11. ", 1)[1].split("\n## ", 1)[0].split())
    assert step.index("check-spec.py") < step.index("references/self-review.md")
    assert 'with `--require "<heading>"` for each section the overlay adds' in step
    assert "fix every error it reports before the fork (its advice is optional)" in step
    review = " ".join((REFS / "self-review.md").read_text(encoding="utf-8").split())
    assert review.index("## Spec check, before the fork") < review.index("## Self-review, in a fork")
    assert "an overlay can't remove one of the script's sections" in review
    assert "Fix every error and run it again until it reports none" in review
    assert 'Run the command in SKILL.md step 11 first (`python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" <spec>`' in review
    assert "An error only the owner can settle (a decision id cited before they decide) goes in the open questions" in review
    assert ("For an amendment, fix the errors in the sections the amendment touches, and list the others for the owner "
            "with the sign-off request rather than fixing them in the amendment.") in review


def test_an_amendment_runs_the_spec_check_first() -> None:
    # #114 (B1d): S7 showed amendments skipping the check, which only self-review.md named for them.
    skill = " ".join(Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8").split())
    amend = skill.split("## Amending an approved spec", 1)[1].split("## Review and audit gate", 1)[0]
    assert ('2. Before any review, run `python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" <spec>` (step 11) on the '
            "amended spec: fix the errors in the sections the amendment touches, and list the others for the owner with "
            "step 3's request. Then audit the amendment") in amend
