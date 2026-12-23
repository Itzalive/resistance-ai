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


def test_mnc1_design_runs_the_spec_stage_with_todays_gates() -> None:
    """MNC1: without phase sessions, `design` still goes on past step 1 and writes the spec at step 4 with today's
    gates. Later tasks add a phase-session condition to steps 1 and 4; the gates table must not move."""
    first = step(DESIGN_STEPS, 1)
    assert "- Otherwise go on." in first
    spec = step(DESIGN_STEPS, 4)
    assert "Load `resistance-engine:specifying-work-items` for each work item, in the feature's order." in flat(spec)
    table = [line for line in spec.splitlines() if line.lstrip().startswith("|")]
    assert digest("\n".join(line.strip() for line in table)) == DESIGN_GATES, "design step 4's gates table changed"


# Frozen on 15175c9, before any #63 edit.
DESIGN_GATES = "4fd9961a794389268d4d3ab5397e78359e979071de50c2945ac3c4bd4b5d7be9"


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
    assert "scripts/check-spec.py" in second and "Then audit the amendment" in second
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


RUN_RECORD = section(text("recording-runs"), "## Run record (one per run)")
STEP_1B = section(text("ship"), "### Step 1b: Write the Run Record")


def test_ac15_a_hand_off_to_another_session_ends_a_run() -> None:
    definition = flat(RUN_RECORD.split("\n\n", 2)[1])
    assert "handed to another session" in definition
    same = bullet(RUN_RECORD, "**The skill that ends the run writes it.**")
    assert "A phase that hands off to another in the same session" in same and "writes none" in same


def test_ac15_a_phase_session_pushes_its_record_before_it_hands_over() -> None:
    own = bullet(RUN_RECORD, "**A phase session writes its own.**")
    assert "a hand-off to another session is its end" in own
    assert "commits it and pushes it with the branch before the message that hands over or reports" in own


def test_ac15_the_spec_session_records_each_amendment_and_a_waiting_requester_none() -> None:
    own = bullet(RUN_RECORD, "**A phase session writes its own.**")
    assert "The spec session writes another after each amendment it runs, pushed before it messages the requester" in own
    assert "a session waiting for an amendment writes none while it waits" in own


def test_the_orchestrator_writes_no_record() -> None:
    own = bullet(RUN_RECORD, "**A phase session writes its own.**")
    assert "orchestrator writes none: it never pushes" in own


def test_k2_a_phase_session_counts_its_reviews_with_tally() -> None:
    reviews = bullet(RUN_RECORD, "**Only this run's reviews.**")
    assert "`review-log.py tally --item <item_id>`" in reviews and "this session's entries after its own last record" in reviews
    assert "`no_usage`" in reviews and "count one only if your own context shows you wrote it" in reviews
    ship = flat(STEP_1B)
    assert "after its last run record" in ship and "highest round" in ship  # kept for a run in one session
    assert "In a phase session (its title `<item> phase: review-and-ship`), take them from `review-log.py tally" in ship


def test_ac12_the_execution_session_carries_the_plan_fields_and_review_and_ship_none() -> None:
    plan = bullet(RUN_RECORD, "**Plan fields only when a plan ran.**")
    assert "In phase sessions the execution session's record carries them" in plan
    assert "the review-and-ship session's leaves them out, since they would count twice" in plan
    ship = flat(STEP_1B)
    assert ("A review-and-ship session leaves them out: the execution session's record carries them, and copying "
            "them would count them twice.") in ship
    assert "Log a slip in this session as a `slip` finding" in ship  # K6: no plan field for it there
    tracker = flat(section(text("executing-plans"), "## Choose the path"))
    assert ("in an execution phase session, they go into that session's own record, with its plan changes and slips, "
            "before it hands over") in tracker


def test_build_and_design_say_a_phase_session_writes_its_own_record() -> None:
    for name in ("build", "design"):
        stops = bullet(section(text(name), "## Throughout"), "**When the run stops in this phase**")
        assert "A hand-off to another phase in the same session writes none" in stops, name
        assert "A phase session writes its own when it finishes its phase, before its hand-over message" in stops, name


def test_ac16_the_missed_hand_back_row_says_who_writes_it() -> None:
    """#63 rule 16: the friction row names the session that writes the note, not just the event."""
    row = [line for line in text("recording-runs").splitlines() if line.startswith("| `missed-hand-back` |")]
    assert len(row) == 1, "expected one missed-hand-back row in the friction table"
    assert "amended a spec whose `**Spec session:**` line names another session" in row[0]
    assert "isn't the fallback amendment session the orchestrator created" in row[0]


# Task 5: the orchestrator in `build`, and where each phase session stops.

PHASE_SESSIONS = (SKILLS / "build" / "references" / "phase-sessions.md").read_text(encoding="utf-8")
HANDOVER = section(PHASE_SESSIONS, "## The handover message")
BEFORE_EACH = section(PHASE_SESSIONS, "## Before each session")
TURNS = section(PHASE_SESSIONS, "## Turns and messages")


def test_build_step_1_sends_a_medium_or_high_work_item_to_phase_sessions_with_create_session() -> None:
    """AC4: only with `create_session`, and never from a phase session; everything else keeps today's routes."""
    first = step(BUILD_STEPS, 1)
    route = bullet(first, "**Phase sessions first:**")
    assert "a Medium or High work item, when this session has `create_session`" in route
    assert "its own title (`get_session` with no `session_id`) isn't a phase title (`<item> phase: <phase>`)" in route
    assert "load [references/phase-sessions.md](references/phase-sessions.md)" in route
    assert ("Low, Small and Trivial work, a session without `create_session`, and a phase session take the routes "
            "below as before") in route
    assert "a phase session stops where its handover says" in route
    routes = bullets(first)
    assert routes.index(route) < routes.index(bullet(first, "**work item** that is Medium or High")), \
        "the phase-session route must come before the route to design"


def test_build_after_compaction_checks_the_title_and_reloads_the_orchestrator() -> None:
    again = bullet(section(text("build"), "## Throughout"), "**After compaction,**")
    assert "Check your own title with `get_session` first" in again
    assert "a phase session stops where its handover says" in again
    assert "an orchestrator (step 1's phase-session route) loads [references/phase-sessions.md]" in again


def test_build_grants_phase_gate_and_the_script_exists() -> None:
    assert 'allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/phase-gate.py" *)' in text("build")
    assert (SKILLS / "build" / "scripts" / "phase-gate.py").is_file()


def test_the_orchestrator_runs_no_phase_writes_no_record_and_never_pushes() -> None:
    intro = flat(PHASE_SESSIONS.split("\n## ", 1)[0])
    assert "You don't run a phase, write a run record or push" in intro
    assert "you never write to the branch" in intro
    assert not re.search(r"(?i)\byou (run|carry out|execute) (each|every|the|a) phase", PHASE_SESSIONS)
    outside = PHASE_SESSIONS.replace(HANDOVER, "")  # the handover is addressed to the phase session
    assert "load `resistance-engine:" not in outside.lower(), "the orchestrator loads no phase skill"
    for command in ("git push", "git commit", "review-log.py", "recording-runs` and write"):
        assert command not in outside.lower(), command


def test_the_four_phases_and_where_each_stops() -> None:
    rows = {line.split("|")[1].strip(): flat(line) for line in section(PHASE_SESSIONS, "## The phases").splitlines()
            if line.startswith("| ") and not line.startswith("| Phase")}
    assert list(rows) == ["spec", "plan", "execution", "review and ship"]
    expected = {
        "spec": ("`<item> phase: spec`", "`design`, up to the spec's gate", "`APPROVED - INDEPENDENT AUDIT`",
                 "`[SPEC-APPROVED]`"),
        "plan": ("`<item> phase: plan`", "`check-plan.py`, self-review and the Alignment line (its steps 9 and 10)",
                 "the Alignment commit"),
        "execution": ("`<item> phase: execution`", "the groups and their checkpoints",
                      "the last group's approved checkpoint, before plan end"),
        "review and ship": ("`<item> phase: review-and-ship`",
                            "the full suites, `reviewing-code`, `survivability` and `ship`"),
    }
    for phase, phrases in expected.items():
        for phrase in phrases:
            assert phrase in rows[phase], (phase, phrase)


def test_the_orchestrator_checks_the_gate_then_creates_then_tells() -> None:
    """Rules 3 and 7: the gate from the pushed branch, then create without asking, then the link and the phase."""
    steps = [flat(step(BEFORE_EACH, n)) for n in (1, 2, 3, 4)]
    assert 'python3 "${CLAUDE_SKILL_DIR}/scripts/phase-gate.py" <spec|plan|execution|ship>' in steps[0]
    assert "Only `PASS <phase> class=<class>` moves the item on" in steps[0]
    assert "On `FAIL`, tell the owner the reason and create nothing" in steps[0]
    assert "A phase session's report is a prompt to check, not evidence" in steps[0]
    assert steps[2].startswith("3. **Create it** with `create_session`, without asking first: its title,")
    assert "`outcome_branch` set to the item's branch" in steps[2]
    assert steps[3].startswith("4. **Then tell the owner** the session's link, which phase it runs, and that its "
                               "questions are answered there.")


def test_the_bound_is_counted_by_title_and_goes_to_the_owner() -> None:
    """AC10: one session per phase per item plus one fallback, counted from the titles; beyond it, the owner."""
    bound = flat(step(BEFORE_EACH, 2))
    assert "`list_sessions` and `children: true`, and count the ones titled `<item> phase: <phase>`" in bound
    assert "at most one session per phase per work item, plus at most one `<item> phase: amendment`" in bound
    assert "A session beyond that, or a count you can't settle from the titles, needs the owner's word." in bound
    fallback = bullet(TURNS, "**The fallback amendment session.**")
    assert "create `<item> phase: amendment` within the bound" in fallback
    assert "When one already exists, create no other: ask the owner." in fallback
    never = bullet(section(PHASE_SESSIONS, "## When it applies"), "**A phase session never orchestrates.**")
    assert "It never creates a session" in never
    assert "`get_session` with no `session_id`" in never


def test_the_handover_holds_rule_4s_fields_in_order() -> None:
    """AC2, AC3: the fields in rule 4's order, the title line first and the plugin check before anything else."""
    items = [flat(step(HANDOVER, n)) for n in range(1, 8)]
    starts = ["1. `Phase session: <phase> for <item>`", "2. The plugin check", "3. The triage line",
              "4. The spec path, from the plan session on, and the plan path, from the execution session on",
              "5. The branch.", "6. The gates: what to load and where to stop.", "7. What to report:"]
    for item, start in zip(items, starts):
        assert item.startswith(start), (start, item[:80])
    check = items[1]
    assert "Before anything else, check that `resistance-engine:*` skills are listed" in check
    assert "version `<version>` at commit `<commit>`" in check and "`gitCommitSha`" in check
    assert "If they're missing, or the version or commit differs, stop: report what you found" in check


def test_the_handover_takes_class_and_paths_only_from_a_pass_and_copies_no_body() -> None:
    """Trust boundary: the handover carries what `phase-gate.py` accepted, never text a phase session wrote."""
    lead = flat(HANDOVER.split("\n1. ", 1)[0])
    assert "copy no spec, plan, issue or report body into it" in lead
    assert "with the class from the last `PASS` line" in flat(step(HANDOVER, 3))
    paths = flat(step(HANDOVER, 4))
    assert "as the last `PASS` accepted them. Never a path or class taken from a report." in paths


def test_the_report_instruction_pushes_first_and_nothing_after() -> None:
    """Rule 13 and R18: the record and the branch are pushed before the one message, and nothing after it."""
    report = flat(step(HANDOVER, 7))
    assert report.index("write and push your run record") < report.index("push the branch") < report.index(
        "send the orchestrator one message")
    assert "Push nothing after that message" in report
    assert "send them to the next phase's session" in report


def test_the_orchestrator_acts_on_turns_and_never_waits() -> None:
    """AC7, rule 8."""
    turns = bullet(TURNS, "**Act on turns only.**")
    assert "a phase session messages you or the owner writes" in turns
    assert "`get_session`, `list_events` with `kinds` set to the kinds you need" in turns
    assert "Don't poll, sleep or schedule a wait, and don't read a phase session's transcript" in turns
    for waiting in ("send_later", "create_trigger", "sleep ", "Monitor"):
        assert waiting not in PHASE_SESSIONS.replace(turns, ""), waiting


def test_messages_are_four_kinds_and_no_session_replies() -> None:
    """R8 (owner, 2026-12-23): no reply to a report or an acknowledgement, so no exchange loops."""
    kinds = bullet(TURNS, "**Four kinds of message.**")
    assert ("A phase session sends only its finish report, a block, an amendment request, and, from the spec "
            'session, "amendment signed off".') in kinds
    assert "You send a phase session nothing but an amendment request you relay." in kinds
    assert "No session replies to a report or an acknowledgement" in kinds


def test_the_reference_never_sends_a_reply_to_a_report() -> None:
    """Negative for R8: every sentence that mentions a reply or an acknowledgement forbids it."""
    sentences = re.split(r"(?<=[.:])\s+", flat(PHASE_SESSIONS))
    for sentence in sentences:
        if re.search(r"(?i)\brepl(y|ies|ied)\b|acknowledg", sentence):
            assert re.search(r"\b(No|never|Never|don't|nothing)\b", sentence), sentence
    assert not re.search(r"(?i)\b(reply|respond|answer) to (the|its|a|each) report", PHASE_SESSIONS)


def test_requests_are_relayed_and_answers_never() -> None:
    """Rule 12."""
    relay = bullet(TURNS, "**Relay requests, never answers.**")
    assert "pass its amendment request on unchanged. Never pass on an answer or a sign-off" in relay
    assert "only the owner's own message in the session running the spec or the amendment counts" in relay


def test_a_version_or_commit_mismatch_stops_later_phases() -> None:
    """AC14, rule 15, R10."""
    version = flat(section(PHASE_SESSIONS, "## The plugin version"))
    assert "the `gitCommitSha` of the `installed_plugins.json` entry" in version
    assert "Check both: `main` has taken merges without a version bump" in version
    assert "give the owner every version and commit listed" in version
    assert ("When a phase session reports the plugin missing, or at another version or commit than yours, tell the "
            "owner both and create no later phase.") in version
    assert "Go on at the new version only on the owner's own word in this session." in version


def test_main_checkout_logs_run_every_phase_in_one_session() -> None:
    """R9 (owner, 2026-12-23): no gate's record can be read from the branch, so phase sessions don't start."""
    start = bullet(section(PHASE_SESSIONS, "## When it applies"), "**Not under `run_logs: main-checkout`.**")
    assert "Read `run_logs` in `.claude/resistance-engine.json` before you create the spec session." in start
    assert "run every phase in this session" in start and "tell the owner why" in start


def test_clean_up_lists_sessions_archives_none_and_returns_to_the_feature() -> None:
    """Rule 14, R11."""
    clean = flat(section(PHASE_SESSIONS, "## Clean-up"))
    assert clean.startswith("Once the `ship` gate passes, list the item's sessions")
    assert "naming any still waiting on an amendment. Archive none yourself." in clean
    assert "go back to the feature's next work item, in its order" in clean
    assert "archive_session" not in PHASE_SESSIONS


def test_design_routes_a_medium_or_high_work_item_to_build_when_phase_sessions_apply() -> None:
    """Rule 1, R11: `/design` and `/build` reach one orchestrator, for a lone item and for each of a feature's."""
    first = step(DESIGN_STEPS, 1)
    lone = bullet(first, "**A lone Medium or High work item, when phase sessions apply**")
    assert "this session has `create_session`" in lone and "isn't a phase title `<item> phase: <phase>`" in lone
    assert "load `resistance-engine:build`, and stop here" in lone
    assert first.index("**A lone Medium or High work item") < first.index("- Otherwise go on.")
    spec = flat(step(DESIGN_STEPS, 4))
    assert ("When phase sessions apply (step 1), load `resistance-engine:build` for each Medium or High work item "
            "instead, one at a time in the feature's order") in spec
    assert "comes back here for the next item once the item has shipped" in spec


def test_a_spec_phase_session_stops_at_the_spec_gate() -> None:
    hand_off = flat(step(DESIGN_STEPS, 5))
    assert ("A spec phase session (its title `<item> phase: spec`) stops at the spec's gate instead and doesn't "
            "load `build`") in hand_off
    assert "writes and pushes its run record and reports to the orchestrator, as its handover says" in hand_off


def test_writing_plans_and_executing_plans_stop_where_the_handover_says() -> None:
    plans = flat(step(section(text("writing-plans"), "## Checklist"), 10))
    assert ("A plan phase session (its title `<item> phase: plan`) stops after the Alignment commit instead, where "
            "its handover says.") in plans
    assert plans.index("Hand the plan to `executing-plans`") < plans.index("A plan phase session")
    straight = flat(text("executing-plans").split("## Before you start", 1)[0])
    assert ("A phase session (its title `<item> phase: <phase>`) starts and stops where its handover says instead: "
            "an execution session stops after the last group's checkpoint, before plan end, and a review-and-ship "
            "session starts at plan end.") in straight
    assert straight.index("run plan end straight through") < straight.index("A phase session (its title")


def test_the_next_session_starts_on_the_pushed_branch() -> None:
    """Rule 4: the new session starts on the branch the last one pushed; only the spec session starts elsewhere."""
    create = flat(step(BEFORE_EACH, 3))
    assert ("`source_revision` set to that branch once it is pushed (the spec session starts from the default "
            "branch)") in create


def test_the_handover_says_what_each_phase_loads_and_what_its_gate_reads() -> None:
    """AC2: a session that follows its handover leaves what `phase-gate.py` checks."""
    gates = flat(step(HANDOVER, 6))
    spec_part, rest = gates.split("Plan: ", 1)
    plan_part, rest = rest.split("Execution: ", 1)
    execution_part, ship_part = rest.split("Review and ship: ", 1)
    assert "load `resistance-engine:design`" in spec_part and "stop at the spec's gate" in spec_part
    assert "on a `**Spec session:**` line in the spec header in your first spec commit" in spec_part
    assert "at its step 2" in plan_part and "stop after the Alignment commit" in plan_part
    assert "`decided: D<n>`, `accepted: AR<n>` or `owner, YYYY-MM-DD`" in plan_part
    assert "at its step 3; stop after the last group's checkpoint" in execution_part
    assert "every task of the plan in its `tasks`, those an earlier record of the session counted" in execution_part
    assert "at its step 3, and run plan end" in ship_part
    assert "every review entry and record has the item id `<id>`" in flat(step(HANDOVER, 7))


def test_a_lower_class_waits_for_the_owner_and_a_merged_branch_is_read_on_the_default() -> None:
    check = flat(step(BEFORE_EACH, 1))
    assert "When the class is lower than the one you last handed over, create nothing until the owner accepts it" in check
    assert "`ship` gate fails because the branch is gone, its pull request was merged: check it with `--branch` set to the default branch" in check
