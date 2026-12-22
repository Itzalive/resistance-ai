# A fresh session per phase, with amendments handed back (#63) Design

> **For agentic workers:** load resistance-engine:executing-plans to carry out this design group by group.

**Goal:** A Medium or High work item in a cloud session with `create_session` runs its four phases in separate sessions that an orchestrator creates and gates from the pushed branch, a later phase hands a spec gap back to the session that owns the spec, and every phase session leaves its own run record.

**Spec:** `docs/specs/2026-12-20-63-phase-per-session.md` (all three slices) — decisions applied: D1, D2, D3, D4, D5, D6, D8, D9, D10, D11, D12, D13, D14

**Architecture:** no model

**Open decisions:** none — assumptions: A1–A7

**Size:** 7 tasks in 4 groups, 2 entry paths (orchestration from `/build` or `/design`; the hand-back from a phase session that finds a spec gap). `review-log.py run-record` gains one friction kind on its existing surface.

**Trust boundary:** changed — see Trust-boundary table

**Risk:** High — lenses: ai-and-model, availability-and-cost

**Confidence:** 80% — the skill text is the usual kind; unknowns: whether a phase session reaches a sibling with `send_message` (spec A14, Task 6 routes through the orchestrator when it can't), whether a child's loaded plugin version is the one the base directory names (A2), and how models follow an orchestrator role they have never run (E11 measures it)

## Approach

The spec settles *where* phases run and *how* an amendment returns; this design decides where each rule lives in the skills, and puts the one rule a model would apply by eye on every handover, the gate check (rule 7), in a script.

**The orchestrator lives in `build`.** `skills/build/references/phase-sessions.md` holds the orchestrator's procedure: when phase sessions apply (rule 1), the handover message (rule 4), the gate check (rule 7), turn handling (rule 8), the bound (rule 9), the version check (rule 15), the fallback amendment session (rule 11) and clean-up (rule 14). `build` step 1 sends a Medium or High work item there when the session has `create_session` and its first message isn't a phase handover; `design` sends such an item to `build` rather than running the spec stage itself, so both `/build` and `/design` reach one copy (rule 1). Rejected: `skills/executing-plans/references/child-sessions.md`, which design §9 and §16 named for parallel shards. `executing-plans` loads only in the execution phase, after the orchestrator has already acted, and a reference is linked one level deep from its own skill's `SKILL.md` (`writing-skills`, "Size and progressive disclosure"); that path stays for #187's shards. Rejected: a new shared skill, since the listed descriptions are at 2,999 of 3,000 characters (`evals/e08-description-budget/check.py`).

**A phase session is told it is one, and where it stops.** The handover message's first line is `Phase session: <phase> for <item>`, followed by the plugin check, triage line, spec and plan paths, branch, gates, stopping point and report instructions (rule 4). `build`, `design`, `writing-plans` and `executing-plans` each say once that a phase session stops where its handover says, because each today hands straight on to the next phase (`executing-plans` line 13 runs plan end "straight through"; `writing-plans` step 10 hands to `executing-plans`; `design` step 5 loads `build`). The marker line is what survives compaction in the summary and what tells `build` and `design` the session is not an orchestrator.

**The gate check is a script: `skills/build/scripts/phase-gate.py`** (rule 7, K5). `phase-gate.py <spec|plan|execution|ship> --ref origin/<branch> --spec <path> [--plan <path>] --item <id>` reads the files at that ref with `git show`, never the working tree, so the orchestrator neither checks out nor merges the branch it doesn't write (rule 6). It prints one line, `PASS <phase>` or `FAIL <phase>: <reason>`, and exits 0 or 1 (2 for bad arguments), so the orchestrator's context holds one line per check instead of the plan and the logs (spec A10). Each gate:
- **spec:** the header's `**Status:**` starts with the class's marker (`APPROVED - INDEPENDENT AUDIT` for Medium, `[SPEC-APPROVED]` for High; the class from the header's `Risk:`), and the header has a `**Spec session:**` line (AC2).
- **plan:** the plan header has the `**Alignment:** [APPROVED - READY FOR EXECUTION]` line, and every row of `## Risk register` whose class cell starts with `High` names an owner decision in its row: a decision id (`D<n>`), an accepted-risk id (`AR<n>`) or the word "owner". A row that names none fails the gate with its id.
- **execution:** the item's latest `CHECKPOINT_REVIEW` entry is `APPROVED`, the item has at least as many `APPROVED` checkpoint entries as the plan's `## Checkpoints` table has groups, and a run record for the item carries the plan fields with `plan` equal to the plan path. The review log records no group id, so "the last group's approval" is read as this count plus the latest entry; requiring the execution session's record also checks rule 13's "record before the hand-over".
- **ship (K5):** a run record for the item counts `CODE_REVIEW` in `reviews`, is later in the log than the item's latest `CODE_REVIEW` entry, and that entry is `APPROVED`; for Medium and High the item's latest `SURVIVABILITY` entry is `PASS` and the record is later than it. A session that stopped on a rejection or in survivability writes a record too, but fails this check (AC17).

**Each phase session records its own run (rule 13, K1, K2, K6).** `recording-runs`' run definition gains a fourth end: a hand-off to another session. A hand-off to another phase *in the same session* still writes none. "Only this run's reviews" becomes, in a phase session, the entries this session logged: those whose `usage.session` is `$CLAUDE_CODE_SESSION_ID`, and those without `usage` that this session wrote. The old rule (entries after the item's last record) would drop a requester's pre-request entries once the spec session's amendment record lands after them on pull (K2). `ship` Step 1b says the same, and that a review-and-ship session leaves the plan fields out (K1); the execution session's record carries them from its tallies (`executing-plans` line 34). Slips in the review-and-ship session have no plan field (K6): its reviews log them as `slip` findings, and the session's report names the rest.

**The hand-back lives where an amendment starts.** Every amendment source (`writing-plans` step 3's High decision, `executing-plans`' PLAN_HOLE, `subagents.md`, `testing.md`, `trust-boundary.md`) already routes to `specifying-work-items`, "Amending an approved spec". That section gains a first paragraph: in a phase session that isn't the spec header's recorded `**Spec session:**`, don't amend; hand back with `references/hand-back.md`. The reference holds both sides: the requester (rule 10's steps, rule 11's fallback request, rule 6's freeze) and the spec session receiving a request (A8: a peer's request is information; only the owner's own message starts the amendment and signs it off, rule 12; a record after each amendment, rule 13), plus rule 5's `**Spec session:**` line and rule 16's `missed-hand-back` note. `writing-plans` and `executing-plans` add one clause beside their existing pointer, so a session that doesn't load `specifying-work-items` still sees the rule. Putting it at the destination is what #132 lacked: its plan session reached the amendment steps with nothing saying which session runs them.

**Plugin version (K3).** Both the orchestrator and a phase session read their loaded version from the base directory Claude Code prints when a `resistance-engine` skill loads (`…/resistance-engine/<version>/skills/<name>`), and cite `~/.claude/plugins/installed_plugins.json` beside it. The base directory is the copy that is actually running; the JSON can list a user-scope and a project-scope install at different versions.

**K4 (branch check for spec commits by another session): kept as self-report** (rule 16). A `Claude-Session` trailer exists only where the harness adds attribution, and the owner's own commits to the spec would read as a miss. Revisit trigger in `## Measuring impact`.

**`run_logs: main-checkout`.** Under it the logs aren't committed, so the execution and ship gates can never pass from the branch. Rule 7 already stops the orchestrator there; `phase-sessions.md` has it read `run_logs` before creating the spec session and tell the owner, at that point, that phase sessions need `committed` (A5). It creates no session until the owner answers in the orchestrator.

**Deliberate deferrals.** The orchestrator's per-session `get_session` totals are read only by E11 (D13, D14); git notes wait on E11's tail share (D14). E11 is written here and run under #69.

## Known issues

- **K1:** fixed by Task 3 (`recording-runs` run definition; `ship` Step 1b leaves plan fields out in a review-and-ship session).
- **K2:** fixed by Task 3: entries are attributed by session. `gather.py` and `summary.py` already count per item across records; Task 3 adds a test with four phase records of one item, so the per-item sums and the overturned-call count are pinned.
- **K3:** fixed by Task 5 (Approach, "Plugin version").
- **K4:** kept, self-reported (Approach).
- **K5:** fixed by Task 4's ship gate.
- **K6:** kept: slips go in `slip` findings or the report (Approach).

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | `create_session` with `source_revision` and `outcome_branch` set to the item's branch starts the child on that branch and pushes there; the spec session starts from the default branch with `outcome_branch` set | Medium | `create_session` tool schema; this plan session was started on `claude/63-phase-per-session` | Task 5's handover steps change; nothing ships that can't be edited |
| A2 | The base directory printed when a skill loads names the loaded plugin version | Medium | this session: `/root/.claude/plugins/cache/resistance-dev/resistance-engine/0.24.0/skills/build` with 0.24.0 in `installed_plugins.json` | Task 5's check reads `installed_plugins.json` alone and reports every listed version |
| A3 | `$CLAUDE_CODE_SESSION_ID` is the value `review-log.py` writes as `usage.session` | Low | #185 plan, "Finding the transcript" | Task 3's attribution names the field differently |
| A4 | A `CHECKPOINT_REVIEW` group ends with one `APPROVED` entry, so the count of approvals reaches the group count only after the last group | Medium | `subagents.md` "Logging"; `inline.md` uses the same checkpoint | an extra approval could pass the execution gate one group early; the execution record (rule 13) still has to exist, so the gate also waits for the session's own hand-over |
| A5 | Cloud repositories that want phase sessions run with `run_logs: committed` (the default) | Medium | `recording-runs` "Where the logs live": under `main-checkout` a container's logs are lost | Task 5's start check is the only cost; an owner who wants `main-checkout` in the cloud keeps one session |
| A6 | `list_sessions` with `children: true` lists the orchestrator's phase sessions, so the bound (rule 9) is counted from it after compaction | Low | `list_sessions` tool schema | the orchestrator counts from its own context and the owner's word |
| A7 | A phase session can find its own id for rule 5 with `get_session` and no `session_id` | Low | spec A16 | rule 5's line is written by the orchestrator in the handover instead |

## Must not change

Spec rows, tested first in Task 1:

- **MNC1** (local CLI, no `create_session`, Medium item: every phase in one session): `build` step 1 still routes a Medium or High work item to `design` when phase sessions don't apply, and `design` step 5 still loads `build`.
- **MNC2** (amendment steps unchanged): `specifying-work-items`' amendment steps 1–3 keep the decision-log row, `check-spec.py`, the `risk-assessor` for High, self-review, audit and the owner's sign-off.
- **MNC3** (Trivial: `build` steps 4–7 in one session): `build` step 1 still sends Trivial, not High, work to step 4, and steps 4–7 are unchanged.

These are skill-text behaviours, so the tests are contract tests on today's text that pass before any edit.

## Callers and blast radius

Searched: `skills/`, `tests/`, `evals/`, `docs/design/`, `agents/`, `hooks/` with `rg -n` for each changed phrase and symbol.

| Changed | Caller, test, fake, mock or assert | Kind | Task | What changes |
|---|---|---|---|---|
| `FRICTION_KINDS` gains `missed-hand-back` | `skills/running-retrospectives/scripts/summary.py:21` copy | copy | 2 | adds the kind |
| same | `tests/scripts/test_retrospective_summary.py:130` (copies equal) | assert | 2 | passes unchanged once both copies have it |
| same | `tests/scripts/test_review_log_cli.py:495` (SKILL.md table equals the CLI's kinds) | assert | 2 | passes once the table row is added |
| `recording-runs` run definition and "The skill that ends the run writes it" | `skills/build/SKILL.md:45`, `skills/design/SKILL.md:32` ("A hand-off to another phase writes none") | caller | 3 | each says a hand-off in the same session writes none and a phase session writes its own |
| same | `tests/scripts/test_run_record_contract.py:31` (`"writes none"` in explore, design, build) | assert | 3 | kept: the phrase stays |
| `ship` Step 1b's "this run's entries" and plan fields | `tests/scripts/test_run_record_contract.py:81` (`after its last run record`, `highest round`) | assert | 3 | kept: both phrases stay |
| `executing-plans` tallies line | `skills/executing-plans/SKILL.md:34` | caller | 3 | names the execution session's own record |
| `executing-plans` "straight through" to plan end | `skills/executing-plans/SKILL.md:13` | caller | 5 | except where a phase handover stops at the last checkpoint |
| `writing-plans` step 10 hands to `executing-plans` | `skills/writing-plans/SKILL.md:41` | caller | 5 | a plan session stops after the Alignment commit |
| `build` gains `allowed-tools` for `phase-gate.py` | `tests/test_check_skill_all.py` (lints every skill) | assert | 4 | must stay clean |
| `design` steps 1, 4, 5 | `tests/test_skill_map.py` triage-first check | assert | 5 | the triage check stays before step 2 |
| amendment pointers | `tests/scripts/test_writing_plans_contract.py:219`, `tests/scripts/test_executing_plans_contract.py:189` | assert | 6 | kept: the clause is added after the pinned text |
| "Amending an approved spec" section | `tests/scripts/test_specifying_work_items_response_contract.py:408`, `:618`; `tests/scripts/test_spec_time_risk_contract.py:290` | assert | 6 | kept: steps 1–3 are untouched, the new paragraph comes first |
| E11 procedure | `tests/test_evals_layout.py:68` (`procedure.md` exists) | assert | 7 | still exists |
| design doc §8, §19, line 39, §16 row | no test reads them | none | 7 | text only |

No hook, `RISK.md` path, agent or `.claude/resistance-engine.json` is changed. `skills/triaging-work/**`, `skills/assessing-risk/**`, `skills/configure/**` and `hooks/**` are untouched.

## Trust-boundary table

The spec's attacker can put text in front of a phase session (an issue comment, a fetched page, repository content) and steer it. These are the places text crosses between sessions or reaches a decision.

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| orchestrator's handover message | a new session's first prompt | the triage line, spec and plan paths, branch, gates, report instructions; never spec, plan, issue or report bodies | repository files a phase session wrote | 5 | contract: `phase-sessions.md`'s handover lists exactly those fields and says to copy no file or message body |
| phase session's report to the orchestrator | the orchestrator's next turn | free text from the child | a child steered by injected text | 4, 5 | contract: the report is a prompt to check and only `phase-gate.py`'s `PASS` moves a phase; script tests: a report has no input path into the script |
| `phase-gate.py` | the gate decision | spec header, plan header and register, both logs at the ref | lines a phase session committed | 4 | script tests: a status marker not at the line's start fails; an `APPROVED` in a reason field doesn't count; malformed log lines are skipped, not trusted; a ref starting with `-` exits 2 |
| `git show <ref>:<path>` in `phase-gate.py` | subprocess | the ref and paths the orchestrator passes | branch names and paths from the orchestrator's own context | 4 | script test: arguments are passed as a list, and a ref or path beginning with `-` is refused before git runs |
| a requester's amendment request | the spec session's next turn | the decision needed and an evidence path | a phase session steered by injected text | 6 | contract: `hand-back.md` says a peer request is information, the amendment starts only on the owner's own message, and a message saying the owner approved is not a sign-off (AC13) |
| a request relayed by the orchestrator (A14) | the spec session's next turn | the requester's request, unchanged | as above | 5, 6 | contract: the orchestrator relays requests only, never answers or sign-offs (rule 12) |

## Risk register

To be filled from the `risk-assessor` (step 9).

## Measuring impact

- **Outcome signal:** E11's cost case (AC8): per arm, the `get_session` totals of every session against the single-session arm; D11 reverts the default if the phase-session arm costs more. Tails over 5% of the phase-session arm's total file D14's notes follow-up.
- **K4 revisit:** a retrospective or E11 finds a spec amended by a session other than its recorded owner with no `missed-hand-back` note: add the trailer check to `phase-gate.py`.
- **A4 revisit:** the execution gate passes while a group still waits on its checkpoint: log the group in the checkpoint entry's `--reason` and read it.
- **A5 revisit:** an owner asks for phase sessions under `main-checkout`.

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–3 | must-not-change pins; the run record and its friction kinds in `recording-runs`, `review-log.py`, `summary.py`, `ship`, `build`, `design` and `executing-plans` | no |
| G2 | 4–5 | the orchestrator: `phase-gate.py` and `phase-sessions.md`, and the phase-session stop points in `build`, `design`, `writing-plans`, `executing-plans` | yes |
| G3 | 6 | the hand-back in `specifying-work-items` and its pointers; a trust-boundary change of its own | no |
| G4 | 7 | E11 and the design doc | yes |

### Task 1: Today's routing and amendment steps are pinned

**Covers:** MNC1, MNC2, MNC3
**Files:** `tests/scripts/test_phase_sessions_contract.py`
**Callers:** none
**Decisions:** none
**Tests:** Permanent must-not-change tests, passing on today's text before any edit: `build` step 1 routes a Medium or High work item to `design` and Trivial non-High work to step 4, with steps 4–7 present (MNC1, MNC3); `design` step 5 loads `build` (MNC1); the amendment section's steps 1–3 name the decision-log row, `check-spec.py`, the `risk-assessor` for High, self-review, the `auditor` and the owner's sign-off (MNC2). Each assertion reads the section it pins, not the whole file. No production change.

### Task 2: A hand-back that didn't happen can be recorded

**Covers:** AC16
**Files:** `skills/recording-runs/scripts/review-log.py`, `skills/running-retrospectives/scripts/summary.py`, `skills/recording-runs/SKILL.md`, `tests/scripts/test_run_records.py`
**Callers:** `summary.py:21` copy; the table-equality asserts in `test_review_log_cli.py:495` and `test_retrospective_summary.py:130`
**Decisions:** spec rule 16, A12
**Tests:** a record with a `missed-hand-back` note is written; the same note with `from` and `to` is refused (only `re-triage` takes them); an unknown kind is still refused; `summary.py` accepts a block whose `friction` counts the kind. The friction table's new row says who writes it: a session that amends a spec whose `**Spec session:**` line names another session and that isn't the fallback session the orchestrator created.

### Task 3: Each phase session writes its own run record

**Covers:** AC12, AC15
**Files:** `skills/recording-runs/SKILL.md`, `skills/ship/SKILL.md`, `skills/build/SKILL.md`, `skills/design/SKILL.md`, `skills/executing-plans/SKILL.md`, `tests/scripts/test_phase_sessions_contract.py`, `tests/scripts/test_retrospective_gather.py`
**Callers:** `build/SKILL.md:45`, `design/SKILL.md:32`, `executing-plans/SKILL.md:34`; asserts in `test_run_record_contract.py:31` and `:81` keep their phrases
**Decisions:** D12, D13, D14, spec rule 13; K1, K2, K6 (Approach)
**Tests:** contract: `recording-runs` names a hand-off to another session as a run's end and says the record is committed and pushed before the hand-over message; in a phase session, this run's entries are those whose `usage.session` is `$CLAUDE_CODE_SESSION_ID` or that the session wrote without `usage`; `ship` Step 1b leaves plan fields out in a review-and-ship session and says why; the execution session's record carries the plan fields from its tallies; the spec session writes one after each amendment, and a waiting requester writes none; the orchestrator writes none. `gather.py --item` over four phase records of one item (spec, plan, execution with plan fields, review-and-ship) and their review entries: `findings` sum each layer once, `runs` is 4, and `overturned` counts the item once. Negative: a fifth record that repeats the execution record's findings would double them, so the fixture's sums are asserted exactly.
**After:** Task 2

### Task 4: The orchestrator reads each gate from the pushed branch

**Covers:** AC1, AC17
**Files:** `skills/build/scripts/phase-gate.py`, `skills/build/SKILL.md` (frontmatter `allowed-tools` only), `tests/scripts/test_phase_gate.py`
**Callers:** none (new)
**Decisions:** spec rule 7, K5, A4 (Approach, "The gate check is a script")
**Tests:** through the CLI against a temporary git repository with a branch ref:
- spec gate: passes on the class's marker at the status line's start with a `**Spec session:**` line; fails with the Medium marker on a High spec, a marker later in the line, or no `**Spec session:**` line.
- plan gate: passes with the Alignment line and High rows naming `D3`, `AR2` or "owner"; fails naming the row id when a High row names none; Medium and Low rows need nothing; fails with no Alignment line.
- execution gate: with three groups, passes at three approvals with the latest entry `APPROVED` and the execution record present; fails at two approvals, when the latest checkpoint entry is `REJECTED`, and when the record is missing or names another plan.
- ship gate: passes on a record counting `CODE_REVIEW` after an `APPROVED` review and, for High, after a `SURVIVABILITY` `PASS`; fails when the latest code review is `REJECTED` (AC17's case of a session that stopped on a rejection), when the latest survivability entry is `FAIL`, when the record precedes the review, and when no record counts `CODE_REVIEW`; a Low item needs no survivability entry.
- reads the ref, not the working tree: an approval present only in the working tree doesn't count.
- a malformed log line is skipped; an `APPROVED` inside a `reason` doesn't count; a ref or path starting with `-` exits 2 before git runs; a missing file fails the gate with its path.
Refactor: the header and table readers share one parser with `check-plan.py` only if the shape is identical; otherwise say why not in the commit.

### Task 5: Phase sessions run from an orchestrator in build

**Covers:** AC1, AC2, AC3, AC4, AC7, AC10, AC14
**Files:** `skills/build/references/phase-sessions.md`, `skills/build/SKILL.md`, `skills/design/SKILL.md`, `skills/writing-plans/SKILL.md`, `skills/executing-plans/SKILL.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** `executing-plans/SKILL.md:13` (plan end straight through, except in a phase session that stops at the last checkpoint); `writing-plans/SKILL.md:41` (a plan session stops after the Alignment commit); `design/SKILL.md` steps 1, 4, 5 (a Medium or High work item goes to `build` when phase sessions apply; a spec phase session stops at the spec gate)
**Decisions:** D1, D2, D5, D8, D10, D11, spec rules 1–4, 7–9, 11, 14, 15; A1, A2, A5, A6 (Approach)
**Tests:** contract, each on the section it pins:
- `build` step 1 sends a Medium or High work item to `references/phase-sessions.md` only when the session has `create_session` and its first message is not a phase handover, and Low, Small and Trivial work keeps today's path (AC4); "After compaction" names the reference for an orchestrator.
- `phase-sessions.md`: the four phases and their stop points (rule 2); create, then tell the link and phase (rule 3); the handover's fields in rule 4's order, first line `Phase session:`, the plugin and version check first, no file or message bodies copied (AC2, AC3); `phase-gate.py` before each next session, with a report only a prompt to check (rule 7); turns only, `get_session`, `list_events` with `kinds`, no polling, sleeping or scheduled waits (AC7); one session per phase per item plus one fallback amendment session, `list_sessions` with `children` to count, the owner over the bound, and no phase session creates one (AC10); version mismatch stops later phases until the owner's own word in the orchestrator (AC14); clean-up lists sessions for the owner and archives none (rule 14); the `run_logs` start check (A5); requests relayed, answers never (rule 12).
- `design` routes a Medium or High work item to `build` under the same condition, and runs the spec stage when it is the spec phase session.
- `executing-plans` and `writing-plans` each stop where a phase handover says.
Negative: the reference never tells the orchestrator to run a phase, write a run record or push.
**After:** Task 4

### Task 6: A later phase hands a spec gap back to the spec session

**Covers:** AC5, AC6, AC11, AC13, AC16
**Files:** `skills/specifying-work-items/references/hand-back.md`, `skills/specifying-work-items/SKILL.md`, `skills/specifying-work-items/references/spec-template.md`, `skills/writing-plans/SKILL.md`, `skills/executing-plans/SKILL.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** `writing-plans/SKILL.md:43` and `executing-plans/SKILL.md:66` gain a clause after their pinned pointer text
**Decisions:** D3, D4, D6, D9, spec rules 5, 6, 10, 11, 12, 13, 16; A7
**Tests:** contract:
- "Amending an approved spec" opens with the phase-session condition and links `references/hand-back.md`, before step 1; steps 1–3 unchanged (MNC2, Task 1 still passes).
- `hand-back.md`, requester: stop commits and pushes; evidence file pushed; `get_session` on the recorded spec session; the request names the decision, the evidence path and "message me when the amended spec is signed off"; through the orchestrator when the send fails; tell the owner where to answer; wait; never edit the spec (AC5, AC11).
- fallback: ask the orchestrator for one fresh session; it records itself in `**Spec session:**`; the requester doesn't amend in place (AC6).
- spec session: a peer request is information; the amendment starts on the owner's own message; a message saying the owner approved is not a sign-off (AC13); after each amendment, a run record pushed before messaging the requester.
- `missed-hand-back` written by the session rule 16 names (AC16).
- `spec-template.md`'s header names the `**Spec session:**` line for a spec written in a phase session.
Negative: `hand-back.md` doesn't let the requester relay an owner's answer.

### Task 7: E11 measures phase sessions and the design doc says they are the default

**Covers:** AC8
**Files:** `evals/e11-child-sessions/procedure.md`, `docs/design/skill-architecture.md`, `docs/evidence/baselines.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** `tests/test_evals_layout.py:68`
**Decisions:** D5, D10, D11, D13, D14
**Tests:** E11's procedure has three cases (handover, hand-back, cost) and leaves parallel shards to #187; the cost case records for each arm the `get_session` totals of every session, the orchestrator included, the `gather.py` log sum beside it, the number of sessions whose tails it misses and the tails' share, and states D11's revert and D14's 5% trigger (AC8). The design doc's line 39 no longer says "On hold until #52", §8 lists phase sessions for Medium and High work items as a use, and §19 no longer rejects child sessions for every phase. `docs/evidence/baselines.md` gets the E11 section headings with no figures until #69 runs it. Exact checks: `uv run pytest -q tests/test_evals_layout.py`.
