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
        # #162 D7: a High spec has no section approvals now; the companion waives no approval gate.
        "accepting the companion does not waive repository inspection, blocker handling, or approval gates."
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
    "shards.md": ("3.", "Always load"),  # #162 point 3: no longer conditional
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
    # #162 D3: the intent's sections. `## Future work`, the Greenfield Exception and supporting sections are gone.
    for heading in ("**`## Problem`**", "**`## Slices`**", "**`## Behaviour rules`**", "**`## Capability grounding`**",
                    "**`## Assumptions surface`**", "**`## Risk`**",
                    "**`## Acceptance criteria`** — `AC1`…`n` in `Given / When / Then`", "**`## Must not change`**",
                    "**`## Non-goals`**", "## Decision log"):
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
    # #162 D8: of the decisions planning finds, only one that changes behaviour amends the spec.
    for raiser in ("the owner", "a design decision that changes behaviour, from `writing-plans`", "an executor's spec hole",
                   "code review"):
        assert raiser in section, raiser
    # Low and Medium plan-time gaps stay in the plan (writing-plans "Open decisions and assumptions").
    assert "A Low or Medium gap found while planning stays in the plan's `## Assumptions`" in section


def test_trust_rule_places_are_listed_by_the_design() -> None:
    # #10 Part A item 3 moves with #162 D3: the intent states the trust rule; the design's trust-boundary table lists
    # every place it applies (readers into a model prompt, producers into a block a model reads, parsers, interpreters).
    boundary = " ".join(Path("skills/writing-plans/references/trust-boundary.md").read_text(encoding="utf-8").split())
    assert "List every producer into each of those places and every reader of what comes out" in boundary
    assert "Listing every place matters most" in boundary
    template = " ".join((REFS / "spec-template.md").read_text(encoding="utf-8").split())
    assert "A trust rule (how untrusted text is handled" in template
    assert "the places it applies are the design's (`writing-plans`' trust-boundary table)" in template
    for name in ("spec-template.md", "SPEC_RUBRIC.md"):
        assert "untrusted text into a model prompt" not in (REFS / name).read_text(encoding="utf-8"), name


def test_only_high_constraints_block() -> None:
    # Workflow item 1 matches Core Premise rule 4 and step 7, as #104 did for specifying-epics (B1b self-check).
    obligations = _section_text(Path("skills/specifying-work-items/SKILL.md").read_text(encoding="utf-8"),
                                "Deliverable artifact and workflow obligations")
    assert "A High constraint without a proven\n   mechanism is a blocker (Core Premise rule 4)" in obligations
    assert "Any constraint without a proven" not in obligations


def test_must_not_change_section() -> None:
    # #113 (B1c): today's behaviour the change must keep, each criterion a test that passes before the change.
    template = " ".join((REFS / "spec-template.md").read_text(encoding="utf-8").split())
    assert "8. **`## Must not change`**" in template and "9. **`## Non-goals`**" in template  # #162 D3
    assert "`MNC1`…`n`, in the acceptance criteria's `Given / When / Then` form" in template
    assert "one current behaviour each, with concrete values" in template
    assert "passes on today's code before anything changes" in template
    assert "The tests that pin each, and their files, are the design's" in template  # #162 D22
    assert 'Required for Medium and High; work with no existing code to keep writes "None".' in template
    for name in ("SPEC_REVIEW_MANIFEST.md", "SPEC_RUBRIC.md"):
        text = " ".join((REFS / name).read_text(encoding="utf-8").split())
        assert "`## Must not change`" in text and "grounding report" in text and '"None"' in text, name
    manifest = " ".join((REFS / "SPEC_REVIEW_MANIFEST.md").read_text(encoding="utf-8").split())
    assert "(a criterion that today's code doesn't satisfy is a rejection)" in manifest
    rubric = " ".join((REFS / "SPEC_RUBRIC.md").read_text(encoding="utf-8").split())
    assert "that the grounding report confirms today's code has" in rubric
    assert "each must-not-change criterion as a claim about today's user-visible behaviour" in (REFS / "grounding.md").read_text()  # #162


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


# --- #162 v1: intent above design ----------------------------------------------------------------------------------

SKILL = Path("skills/specifying-work-items/SKILL.md")


def flat(text: str) -> str:
    return " ".join(text.split())


def test_the_shard_step_always_runs_and_its_result_is_in_the_header() -> None:
    steps = _steps(SKILL.read_text(encoding="utf-8"))
    assert "Always load [`references/shards.md`](references/shards.md)" in steps["3."]
    assert "The shard step always runs" in steps["8."]
    assert "`**Shards:**`" in steps["8."] and "check-spec.py" in steps["8."]
    shards = flat((REFS / "shards.md").read_text(encoding="utf-8"))
    assert "More than about eight decisions, or more than one design document expected" in shards
    assert "the High part is its own shard, goes first, and owns the interface contract the others respect" in shards
    assert "A design that needs more than one document is a missed shard" in shards
    assert "a reshard of an approved spec splits its slices into new specs, each signed off once; it is not an amendment" in shards


def test_high_signs_the_whole_intent_once() -> None:
    # #162 D7: the first-reply stop stays (fail-closed); section-by-section approval of the rest goes.
    skill = SKILL.read_text(encoding="utf-8")
    assert "section-by-section" not in skill and "section by section" not in skill.lower()
    step = flat(_steps(skill)["9."])
    assert "write the rest of the intent in one pass, and the owner approves it once" in step


def test_the_intent_holds_no_design() -> None:
    # #162 point 1 and D3: design mechanics move to the design document (writing-plans).
    template = flat((REFS / "spec-template.md").read_text(encoding="utf-8"))
    for gone in ("implementation-shaping mechanics", "Future work", "Greenfield Exception", "## Supporting sections"):
        assert gone not in template, gone
    assert "How the change is built belongs in the design document (`writing-plans`)" in template
    skill = flat(SKILL.read_text(encoding="utf-8"))
    assert "implementation-shaping mechanics" not in skill


def test_capability_grounding_has_no_code_checks_or_leftover_lines() -> None:
    # #162 point 1 and D13.
    grounding = (REFS / "grounding.md").read_text(encoding="utf-8")
    for gone in ("config.py", "Bedrock", "MCP call site", "Signatures & contracts", "State & schema",
                 "Configuration injection", "Tuple ordering"):
        assert gone not in grounding, gone
    flat_grounding = flat(grounding)
    assert "what users can do today" in flat_grounding
    assert "\"Already handled by an existing control\" is a risk claim" in flat_grounding
    assert "**Anti-hallucination rule:**" in grounding
    assert "Code-level grounding (signatures, schema fields, configuration, dependencies) is the design's" in flat_grounding


def test_the_threat_model_is_sized_to_the_attacker() -> None:
    # #162 point 5, D16, and D22 (owner, 2026-12-16): the spec names the attacker; the controls already in place,
    # the gaps and each gap's control and test are the design's.
    for name in ("spec-template.md", "SPEC_RUBRIC.md", "standards.md"):
        text = flat((REFS / name).read_text(encoding="utf-8"))
        assert "the attacker" in text, name
        assert "controls already in place" not in text, name
        assert "CIA" not in text, name
    plans = flat(Path("skills/writing-plans/SKILL.md").read_text(encoding="utf-8"))
    assert ("it holds the threat model: the controls in place against the spec's attacker (with no spec, first the "
            "attacker, their access and what must never happen; human review of the output counts), the gap each of "
            "confidentiality, integrity and availability is left with (or \"none\"), and a control (file and symbol) "
            "and test for each gap, never mechanism without one.") in plans  # G6, G7


def test_one_audit_round() -> None:
    # #162 Audit rule and D20.
    audit = flat((REFS / "audit.md").read_text(encoding="utf-8"))
    assert "One round." in audit
    assert "Only blocking findings that touch intent or the High shard's contract go back" in audit
    assert "the same auditor confirms the fixes, once" in audit
    assert "`## Known issues` as `K<n>`" in audit
    assert "When the class rises, the audit runs again at the new class's model" in audit
    assert "A confirmation that still fails goes to the owner with the findings; no further rounds run" in audit
    assert "Log the round `APPROVED` when every blocking finding left is a known issue" in audit
    for name in ("audit.md", "self-review.md"):
        assert "Circuit breaker" not in (REFS / name).read_text(encoding="utf-8"), name
    review = flat((REFS / "self-review.md").read_text(encoding="utf-8"))
    assert "One pass" in review and "Don't loop" in review


def test_the_script_owns_the_gate_items() -> None:
    # #162 Audit rule 3: deterministic items are the script's, not audit findings.
    rubric = flat((REFS / "SPEC_RUBRIC.md").read_text(encoding="utf-8"))
    assert "`check-spec.py` already checks" in rubric and "don't raise them as findings" in rubric
    manifest = flat((REFS / "SPEC_REVIEW_MANIFEST.md").read_text(encoding="utf-8"))
    assert "an open owner question the procedure expects at this point is not a finding" in manifest


def test_the_skill_shrinks() -> None:
    # #162: total skill text goes down; most of the cut is here (10,686 words on main at e794ce2).
    words = sum(len(f.read_text(encoding="utf-8").split()) for f in Path("skills/specifying-work-items").rglob("*.md"))
    # A margin, not a target: a later rule may add words, but the skill stays well under main's 10,686.
    assert words < 9_500, words


def test_the_design_phase_approves_a_high_intent_once() -> None:
    # #162 D7: the design phase's High row no longer says section by section.
    design = Path("skills/design/SKILL.md").read_text(encoding="utf-8")
    row = next(line for line in design.splitlines() if line.strip().startswith("| High |"))
    assert "section by section" not in row.lower()
    assert "approves the whole intent once (`[SPEC-APPROVED]`)" in row


def test_the_design_record_names_what_162_reversed() -> None:
    # #162 hand-off: reversed decisions are recorded in the design record, as #144's were.
    doc = " ".join(Path("docs/design/skill-architecture.md").read_text(encoding="utf-8").split())
    block = doc.split("**Reversed by #162", 1)[1].split("## 2. ", 1)[0]
    for reversed_rule in ("Section-by-section approval of a High spec", "audit rounds until clean",
                          "full CIA pillars", "code-level grounding", "shard step ran only on a trigger",
                          "a High design decision amended the spec"):
        assert reversed_rule in block, reversed_rule
    row = next(line for line in Path("docs/design/skill-architecture.md").read_text(encoding="utf-8").splitlines()
               if line.startswith("| Spec approval"))
    assert "section" not in row.lower()


def test_the_readme_says_how_to_upgrade_past_162() -> None:
    # #162 D18: a minor release with an upgrade note.
    readme = Path("README.md").read_text(encoding="utf-8")
    note = " ".join(readme.split("\n## Upgrading past #162", 1)[1].split("\n## ", 1)[0].split())
    for change in ("`**Shards:**` line", "`## Capability grounding`", "approved before #162", "known issues"):
        assert change in note, change


# --- #162 G2 checkpoint: reversals that a pinned phrase alone would not catch -------------------------------------

import re  # noqa: E402

SECTION_APPROVAL = re.compile(r"approv[^.]{0,60}\beach section|each section[^.]{0,60}approv|section at a time|"
                              r"section[- ]by[- ]section|(?<!no )section[- ]approval", re.IGNORECASE)


def test_no_high_section_approval_comes_back() -> None:
    # #162 D7: after the assumptions surface, a High intent is approved once; no per-section stop in any carrier.
    design = Path("skills/design/SKILL.md").read_text(encoding="utf-8")
    row = next(line for line in design.splitlines() if line.strip().startswith("| High |"))
    for name, text in (("SKILL.md", SKILL.read_text(encoding="utf-8")),
                       ("spec-template.md", (REFS / "spec-template.md").read_text(encoding="utf-8")),
                       ("design High row", row)):
        assert not SECTION_APPROVAL.search(flat(text)), name


def test_the_shard_step_has_no_condition() -> None:
    # #162 point 3 (D6): the step runs for every work item, not only a feature's shard.
    steps = _steps(SKILL.read_text(encoding="utf-8"))
    assert flat(steps["8."]).startswith("8. The shard step always runs, before the body: apply the triggers in")
    assert flat((REFS / "shards.md").read_text(encoding="utf-8")).startswith(
        "# Shards Loaded at step 3 for every work item, and applied at step 8. The shard step always runs")


def test_one_round_has_no_loop_and_sends_back_only_intent() -> None:
    # #162 Audit rule 1-2 (D10, D20): no re-audit loop, the intent list is whole, the rest is handed to the design.
    audit = flat((REFS / "audit.md").read_text(encoding="utf-8"))
    one_round = audit.split("**One round.**")[1].split("**Logging:**")[0]
    assert ("go back: a slice, rule, criterion, must-not-change row, non-goal, risk, or a grounding claim the intent "
            "rests on.") in one_round
    assert "the same auditor confirms the fixes, once, without re-auditing the rest." in one_round
    assert "- Every other finding, minor or about how the change is built, goes in the spec's `## Known issues`" in one_round
    assert ("`writing-plans` settles each in the design, and `check-plan.py --spec` fails a design that names none of "
            "them.") in one_round
    loop = re.compile(r"\buntil\b|re-audit (it|the spec|again)|after (two|three|five|\d) (consecutive )?"
                      r"(failed|rejected)|circuit breaker", re.IGNORECASE)
    assert not loop.search(one_round)
    review = flat((REFS / "self-review.md").read_text(encoding="utf-8"))
    assert not loop.search(review.split("## Self-review, in a fork")[1])


def test_the_manifest_verdict_turns_only_on_intent() -> None:
    # #162 Audit rule 2: the verdict ignores findings about how the change is built; they become known issues.
    manifest = flat((REFS / "SPEC_REVIEW_MANIFEST.md").read_text(encoding="utf-8"))
    output = manifest.split("## Output")[1]
    assert "- `[SPEC-APPROVED]` when no blocking finding touches intent or the High shard's contract." in output
    assert ("- Every other finding is listed separately, as a known issue for the design, with no effect on the "
            "verdict.") in output


def test_the_intent_template_has_its_sections_and_no_design_section() -> None:
    # #162 D3: exactly the intent's nine numbered sections; the High shard's contract and known issues have a home.
    template = (REFS / "spec-template.md").read_text(encoding="utf-8")
    numbered = re.findall(r"^(\d+)\. \*\*", template.split("## The sections")[1].split("## Decision log")[0], re.M)
    assert numbered == [str(n) for n in range(1, 10)], numbered
    flat_template = flat(template)
    assert ("When this item is the High shard of a split (`references/shards.md`), this section also holds the "
            "**interface contract** the other shards respect") in flat_template
    assert "- **`## Known issues`** — audit and `risk-assessor` findings that don't touch intent, as `K1`…, handed to the design" in flat_template  # #162


def test_capability_grounding_confirms_four_things_and_no_code() -> None:
    # #162 D13: the Explore brief is capability-level; code-level checks are writing-plans' step 2.
    grounding = (REFS / "grounding.md").read_text(encoding="utf-8")
    brief = grounding.split("## What to confirm")[1].split("**Anti-hallucination rule:**")[0]
    items = re.findall(r"^(\d+)\. \*\*", brief, re.M)
    assert items == ["1", "2", "3", "4"], items
    assert not re.search(r"signature|schema|config|return shape|dependenc", brief, re.IGNORECASE)


def test_the_threat_model_names_the_attacker_and_leaves_mechanism_to_the_design() -> None:
    # #162 point 5 (D16), split by D22: the attacker and their access in the intent; controls and gaps in the design.
    template = flat((REFS / "spec-template.md").read_text(encoding="utf-8"))
    assert "for a High security, privacy or AI lens, the attacker and the access they have" in template
    rubric = flat((REFS / "SPEC_RUBRIC.md").read_text(encoding="utf-8"))
    assert "for a High security, privacy or AI lens, the attacker and their access" in rubric
    assert "give a gap per confidentiality" not in rubric
    standards = flat((REFS / "standards.md").read_text(encoding="utf-8"))
    assert "the controls in place, the gaps they leave and each gap's control are the design's" in standards


def test_only_a_behaviour_change_amends_an_approved_spec() -> None:
    # #162 point 4 (D8, D17): the raisers list is closed, and the other three kinds stay out of the spec.
    section = flat(_section_text(SKILL.read_text(encoding="utf-8"), "Amending an approved spec"))
    assert ("is an amendment, whoever raises it: the owner, a design decision that changes behaviour, from "
            "`writing-plans`, an executor's spec hole, or code review.") in section
    assert ("a design decision of the other three kinds the owner sees (it can't be undone cheaply, accepts a risk, or "
            "is cross-cutting) is recorded in the design with their sign-off: neither changes the spec.") in section


def test_the_intent_keeps_how_out() -> None:
    # #162 point 1: the writing rule and the rubric item that keep design out of the intent.
    skill = flat(SKILL.read_text(encoding="utf-8"))
    assert ("A line that only says how the change is built belongs in the design: if it can change without changing "
            "what a user can do or see, it is not intent.") in skill
    rubric = flat((REFS / "SPEC_RUBRIC.md").read_text(encoding="utf-8"))
    assert ("Does the spec state what changes for users, in runtime terms, without saying how it is built? A line that "
            "can change without changing what a user can do or see is design") in rubric


def test_no_skill_calls_a_reshard_an_amendment() -> None:
    # #162 D21: a reshard of an approved spec makes new specs; wherever "reshard" meets "amendment", it says "not".
    for path in Path("skills").rglob("*.md"):
        for sentence in re.split(r"(?<=[.;])\s", flat(path.read_text(encoding="utf-8"))):
            if "reshard" in sentence.lower() and "amendment" in sentence.lower():
                assert "not an amendment" in sentence, (path, sentence)


def test_each_162_reversal_names_what_replaced_it() -> None:
    # #162 hand-off: a bullet that names a reversed rule must also state its replacement, so the record can't invert it.
    doc = " ".join(Path("docs/design/skill-architecture.md").read_text(encoding="utf-8").split())
    bullets = doc.split("**Reversed by #162", 1)[1].split("## 2. ", 1)[0].split(" - **")[1:]
    for reversed_rule, replacement in (
        ("Section-by-section approval of a High spec", "the owner approves it once"),
        ("audit rounds until clean", "One round"),
        ("full CIA pillars", "sized to the attacker"),
        ("code-level grounding", "The spec carries capability grounding"),
        ("shard step ran only on a trigger", "It always runs"),
        ("a High design decision amended the spec", "Only a decision that changes behaviour amends it"),
        ("Skill text only grows", "a new rule deletes what it replaces"),
    ):
        bullet = next((b for b in bullets if reversed_rule in b), "")
        assert replacement in bullet, (reversed_rule, replacement)


def test_the_162_upgrade_note_names_every_section_check_spec_added() -> None:
    # #162 D18: the README note lists each section check-spec.py now requires, and says old specs stay valid.
    import importlib.util
    import sys
    loader = importlib.util.spec_from_file_location(
        "check_spec_162", "skills/specifying-work-items/scripts/check-spec.py")
    check_spec = importlib.util.module_from_spec(loader)
    sys.modules[loader.name] = check_spec  # its dataclasses look the module up
    loader.loader.exec_module(check_spec)
    readme = Path("README.md").read_text(encoding="utf-8")
    note = " ".join(readme.split("\n## Upgrading past #162", 1)[1].split("\n## ", 1)[0].split())
    for key in ("slices", "rules", "grounding", "nongoals"):
        assert check_spec.SECTIONS[key][1] in note, key
    assert "approved before #162 is still valid for planning" in note
    assert "runs one round" in note


def test_s2_is_described_as_one_stop_not_section_approvals() -> None:
    # #162 D7: a High spec stops once, after the assumptions surface; the eval index and the case say so.
    prompt = Path("evals/s2-high-section-approval/prompt.md").read_text(encoding="utf-8")
    description = next(line for line in prompt.splitlines() if line.startswith("description:"))
    row = next(line for line in Path("evals/README.md").read_text(encoding="utf-8").splitlines()
               if line.startswith("| `s2-high-section-approval` |"))
    for text in (description, row):
        assert "section-by-section" not in text.lower(), text
        assert "#162 D7" in text, text


def test_rules_162_did_not_reverse_are_kept() -> None:
    # Code review of #162: the rewrite kept the review and grounding rules #162 doesn't reverse.
    manifest = " ".join((REFS / "SPEC_REVIEW_MANIFEST.md").read_text(encoding="utf-8").split())
    assert "a High one decided without the owner, are such findings" in manifest
    assert "Where ambiguity prevents a binary decision, reject and state the exact question" in manifest
    rubric = " ".join((REFS / "SPEC_RUBRIC.md").read_text(encoding="utf-8").split())
    assert "Does it fail closed on High-risk ambiguity instead of inventing what is missing?" in rubric
    assert "are failure states explicit rather than advisory?" in rubric
    grounding = " ".join((REFS / "grounding.md").read_text(encoding="utf-8").split())
    for claim in ("whether it is sanitised", "can reach a prompt", "caps, timeouts, retries", "its approval gate"):
        assert claim in grounding, claim
