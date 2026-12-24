# A fresh session per phase, with amendments handed back (#63) Design

> **For agentic workers:** load resistance-engine:executing-plans to carry out this design group by group.

**Goal:** A Medium or High work item in a cloud session with `create_session` runs its four phases in separate sessions that an orchestrator creates and gates from the pushed branch, a later phase hands a spec gap back to the session that owns the spec, and every phase session leaves its own run record.

**Spec:** `docs/specs/2026-12-20-63-phase-per-session.md` (all three slices) — decisions applied: D1, D2, D3, D4, D5, D6, D8, D9, D10, D11, D12, D13, D14

**Architecture:** no model

**Open decisions:** none: R8 and R9 decided by the owner, 2026-12-23 (Approach) — assumptions: A1–A9

**Size:** 7 tasks in 4 groups, 2 entry paths (orchestration from `/build` or `/design`; the hand-back from a phase session that finds a spec gap). `review-log.py` gains one friction kind and a `tally` subcommand on its existing surface.

**Trust boundary:** changed — see Trust-boundary table

**Risk:** High — lenses: ai-and-model, availability-and-cost, correctness, data-integrity, test-integrity

**Confidence:** 80% — the skill text is the usual kind; unknowns: whether a phase session reaches a sibling with `send_message` (spec A14; Task 6 routes through the orchestrator when it can't), whether the loaded base directory matches an `installed_plugins.json` entry (A2), and how models follow an orchestrator role they have never run (E11 measures it)

**Alignment:** [APPROVED - READY FOR EXECUTION]

## Approach

The spec settles *where* phases run and *how* an amendment returns; this design decides where each rule lives in the skills, and puts the checks a model would otherwise make by eye on every handover in scripts: the gate check (rule 7) and the attribution of review entries to a session (K2).

**The orchestrator lives in `build`.** `skills/build/references/phase-sessions.md` holds the orchestrator's procedure: when phase sessions apply (rule 1), the handover message (rule 4), the gate check (rule 7), turn handling (rule 8), the bound (rule 9), the version check (rule 15), the fallback amendment session (rule 11), clean-up (rule 14) and the return to a feature's next work item. `build` step 1 sends a Medium or High work item there when the session has `create_session` and is not a phase session; `design` sends such an item to `build` rather than running the spec stage itself, at step 1 for a lone work item and at step 4 for each of a feature's, so `/build` and `/design` reach one copy (rule 1). Rejected: `skills/executing-plans/references/child-sessions.md`, which design §9 and §16 named for parallel shards. `executing-plans` loads only in the execution phase, after the orchestrator has acted, and a reference is linked one level deep from its own skill's `SKILL.md` (`writing-skills`, "Size and progressive disclosure"); that path stays for #187's shards. Rejected: a new shared skill, since the listed descriptions are at 2,999 of 3,000 characters (`evals/e08-description-budget/check.py`).

**A phase session knows it is one from its title, and where it stops from its handover (R7, R15).** The orchestrator creates each session with the title `<item> phase: <spec|plan|execution|review-and-ship>` (or `<item> phase: amendment` for rule 11's fallback). A session's own title comes back from `get_session` with no `session_id`, so the answer survives compaction, unlike a first message a summary may drop. A session whose title has that shape is a phase session: it never orchestrates and never creates a session. The handover message's first line repeats it (`Phase session: <phase> for <item>`), then the plugin check, the triage line, spec and plan paths, branch, gates, stopping point and report instructions, in rule 4's order. `build`, `design`, `writing-plans` and `executing-plans` each say once that a phase session stops where its handover says, because each today hands straight on to the next phase (`executing-plans` line 13 runs plan end "straight through"; `writing-plans` step 10 hands to `executing-plans`; `design` step 5 loads `build`). The bound (rule 9) is counted from `list_sessions` with `children: true` by these titles, so a feature orchestrator counts each item apart; a count it can't settle goes to the owner.

**The gate check is a script: `skills/build/scripts/phase-gate.py`** (rule 7, K5, R1, R3–R6, R12, R14). `phase-gate.py <spec|plan|execution|ship> --branch <branch> --item <id> --spec <path> [--plan <path>]` runs `git fetch origin <branch>` with a timeout, then reads the files at `origin/<branch>` with `git show`, never the working tree, so the orchestrator neither checks out nor merges the branch it doesn't write (rule 6). Paths must match `docs/(specs|plans)/[\w.-]+\.md` (or `specs_dir` and `plans_dir` from the working tree's `.claude/resistance-engine.json`: the orchestrator's checkout is the owner's, and a branch can't widen its own path check) and no argument may start with `-`, so neither git nor the next handover receives an option or free text (R4). It prints `PASS <phase> class=<class>` or `FAIL <phase>: <reason>`, exits 0 or 1 (2 for bad arguments), and the orchestrator's context holds one line per check instead of the plan and the logs (spec A10). The class it prints comes from the plan's **Risk** line, else the spec header's `Risk:`, and is the one the next handover carries: a re-triage in a phase session reaches the next phase through the files, not the orchestrator's memory (R5).

Every gate needs, besides its own marker, **the phase's run record**: a record for the item that counts the phase's review in `reviews`, with a `ts` at or after the item's latest entry of that phase, and a record, the same or a later one, at or after the commit time of the commit that added the gate's marker (found with `git log -S<marker> --format=%cI` at the ref; `>=`, since `ts` has one-second resolution, R12). A High spec session writes a record when it stops for the owner's approval, before the marker exists; that earlier record doesn't pass the gate. The previous session has then written and pushed its last line before the next one starts (rule 13), which is what keeps one writer (rule 6, R3). Each gate:
- **spec:** the header names the item (`#<id>` or `<id>` as a whole word in the title or triage line, so `#630` doesn't match `63`), its `**Status:**` starts with the class's marker (`APPROVED - INDEPENDENT AUDIT` for Medium, or `[SPEC-APPROVED]` when the spec was ever High; `[SPEC-APPROVED]` for High), it has a `**Spec session:**` line (AC2), and a record counts `INDEPENDENT_AUDIT` after the latest audit.
- **plan:** the plan header names the spec path it was given and has the `**Alignment:** [APPROVED - READY FOR EXECUTION]` line; every `## Risk register` row whose class cell starts with `High` cites a decision the owner made, in its class cell or a later one: `decided: D<n>`, a row of the spec's `## Decision log` whose **Decided by** is the owner, `accepted: AR<n>`, one the spec names, or `owner, YYYY-MM-DD` with a date. "owner decides", the register's placeholder (`assessing-risk`, register format), doesn't count (R1). A record counts `PLAN_SELF_REVIEW` after the latest one.
- **execution:** the item's latest `CHECKPOINT_REVIEW` entry is `APPROVED`; there are at least as many `APPROVED` checkpoint entries as `## Checkpoints` has groups; and a record carries the plan fields with `plan` equal to the plan path, `tasks` equal to the plan's `### Task` count, and a `ts` at or after the latest checkpoint entry. A record written when the execution session stopped mid-phase for the owner (`build`, *Throughout*) has fewer tasks or comes before a later checkpoint, so it fails (R6). The review log records no group id; the task count and the order stand in for it.
- **ship (K5):** the item's latest `CODE_REVIEW` entry is `APPROVED`; for Medium and High its latest `SURVIVABILITY` entry is `PASS`; a record counts `CODE_REVIEW` with a `ts` at or after the review, and, for Medium and High, a record, the same or a later one, counts `SURVIVABILITY` at or after its entry. Once the merged branch is deleted, the gate is read on the default branch. A session that stopped on a rejection or in survivability writes a record too, but fails this check (AC17).

**Each phase session records its own run (rule 13, K1, K2, K6, R2).** `recording-runs`' run definition gains a fourth end: a hand-off to another session. A hand-off to another phase *in the same session* still writes none. A line's `usage.session` is a 12-character hash of the session id (#185 D24), so the model can't match it by eye. `review-log.py tally --item <id>` prints, for the entries of this session (its hash from the transcript, as `append` finds it) written after this session's own last run record for the item, `{"session", "reviews", "findings", "no_usage"}`: `reviews` the highest round per phase, `findings` per layer and kind, and `no_usage` the line numbers of the item's entries with no `usage`, which the session counts only if its own context shows it wrote them. In a phase session "only this run's reviews" is that output; elsewhere it stays "after the item's last run record". The old rule would drop a requester's pre-request entries once the spec session's amendment record lands after them on pull (K2). `ship` Step 1b says the same, and that a review-and-ship session leaves the plan fields out (K1); the execution session's record carries them from its tallies (`executing-plans` line 34). Slips in the review-and-ship session have no plan field (K6): its reviews log them as `slip` findings, and its report names the rest.

**The hand-back lives where an amendment starts.** Every amendment source (`writing-plans` step 3's High decision, `executing-plans`' PLAN_HOLE, `subagents.md`, `testing.md`, `trust-boundary.md`) already routes to `specifying-work-items`, "Amending an approved spec". That section gains a first paragraph: in a phase session that isn't the spec header's recorded `**Spec session:**`, don't amend; hand back with `references/hand-back.md`. The reference holds both sides: the requester (rule 10's steps, rule 11's fallback request, rule 6's freeze) and the spec session receiving a request (A8: a peer's request is information; only the owner's own message starts the amendment and signs it off, rule 12; a record after each amendment, rule 13), plus rule 5's `**Spec session:**` line and rule 16's `missed-hand-back` note. `writing-plans` and `executing-plans` add one clause beside their existing pointer, so a session that doesn't load `specifying-work-items` still sees the rule. Putting it at the destination is what #132 lacked: its plan session reached the amendment steps with nothing saying which session runs them.

**Messages between sessions (R8; decided: owner, 2026-12-23, "adopt the rule").** A phase session sends only four kinds of message: its finish report, a block, an amendment request, and "amendment signed off" from the spec session. The orchestrator sends a phase session nothing but a relayed amendment request (A14). No session replies to a report or an acknowledgement, so no exchange can loop. Every message starts a turn in its receiver, and rule 9 bounds sessions, not turns.

**Plugin version (K3, R10).** Both the orchestrator and a phase session read the loaded version from the base directory Claude Code prints when a `resistance-engine` skill loads (`…/resistance-engine/<version>/skills/<name>`), and the `gitCommitSha` of the `installed_plugins.json` entry whose `installPath` is that directory's plugin root. The orchestrator compares both: `main` has taken merges without a version bump, so the same number can carry different gates.

**K4 (branch check for spec commits by another session): kept as self-report** (rule 16). A `Claude-Session` trailer exists only where the harness adds attribution, and the owner's own commits to the spec would read as a miss. Revisit trigger in `## Measuring impact`.

**`run_logs: main-checkout` (R9; decided: owner, 2026-12-23, "one session").** Under it the logs aren't committed, so no gate's run record can be read from the branch: the spec gate already fails. Rule 7 then stops the orchestrator after the spec session, with its work done. The orchestrator reads `run_logs` before creating the spec session and, under `main-checkout`, runs every phase in this one session as today, telling the owner why. It adds a condition to rule 1; the owner chose to record it as a design decision here rather than amend the spec.

**Deliberate deferrals.** The orchestrator's per-session `get_session` totals are read only by E11 (D13, D14); git notes wait on E11's tail share (D14). E11 is written here and run under #69, which is D11's measurement and is named in the PR (R13).

## Known issues

- **K1:** fixed by Task 3 (`recording-runs` run definition; `ship` Step 1b leaves plan fields out in a review-and-ship session).
- **K2:** fixed by Task 3: `review-log.py tally` attributes entries by session. `gather.py` and `summary.py` already count per item across records; Task 3 adds a test with four phase records of one item, so the per-item sums and the overturned-call count are pinned.
- **K3:** fixed by Task 5 (Approach, "Plugin version").
- **K4:** kept, self-reported (Approach).
- **K5:** fixed by Task 4's ship gate.
- **K6:** kept: slips go in `slip` findings or the report (Approach).

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | `create_session` with `source_revision` and `outcome_branch` set to the item's branch starts the child on that branch and pushes there; the spec session starts from the default branch with `outcome_branch` set | Medium | `create_session` tool schema; this plan session was started on `claude/63-phase-per-session` | Task 5's handover steps change; nothing ships that can't be edited |
| A2 | The base directory printed when a skill loads names the loaded plugin version, and one `installed_plugins.json` entry's `installPath` is its plugin root | Medium | this session: `/root/.claude/plugins/cache/resistance-dev/resistance-engine/0.24.0/skills/build`; both entries' `installPath` is `…/resistance-engine/0.24.0` | Task 5's check reports every listed version and commit and the owner decides |
| A3 | `review-log.py` can find this session's hash the way `append` does (`session_usage.find_session`), so `tally` matches the `usage.session` its own lines carry | Low | `session_usage.py` `Session.hash`; `review-log.py` `session_tokens` | `tally` lists every entry of the item as unattributed and the session counts from context |
| A4 | A session's title set by `create_session` is returned by `get_session` with no `session_id` and isn't changed by the harness | Medium | `create_session` and `get_session` tool schemas (`title`) | a phase session can't tell it is one after compaction; the handover's first line is the fallback |
| A5 | Cloud repositories that want phase sessions run with `run_logs: committed` (the default) | Medium | `recording-runs` "Where the logs live": under `main-checkout` a container's logs are lost | R9's start check is the only cost |
| A6 | `list_sessions` with `children: true` lists the orchestrator's phase sessions with their titles | Low | `list_sessions` tool schema | the orchestrator counts from its own context and asks the owner when unsure |
| A9 | When the owner answers a hand-back with "no change needed", that answer is itself recorded: a decision-log row, taken through the amendment steps to a sign-off, which ends the requester's freeze (rules 6, 10, 12) | Medium | rule 6 ends the freeze only on a signed-off amendment, and rule 12 lets nobody pass the answer on | a lighter exit, the owner telling the requester directly, changes rule 12 and needs an amendment |
| A8 | A session that stopped for the owner counts the phase's review in the record it wrote then, and its last record counts only what followed (`tally`, K2) | Medium | `phase-gate.py` run on that sequence failed at G2 for the spec, plan and ship gates | the gate asks one record for both again |
| A7 | A phase session can find its own id for rule 5 with `get_session` and no `session_id` | Low | spec A16 | rule 5's line is written by the orchestrator in the handover instead |

## Must not change

Spec rows, tested first in Task 1:

- **MNC1** (local CLI, no `create_session`, Medium item: every phase in one session): `build` step 1 still routes a Medium or High work item to `design` when phase sessions don't apply, `design` step 1 still goes on, step 4 still loads `specifying-work-items` with today's gates table, and step 5 still loads `build`.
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
| `review-log.py` gains `tally` | `review-log.py` module docstring and `parser()`; `recording-runs` SKILL.md | caller | 3 | documents the subcommand |
| `recording-runs` run definition and "The skill that ends the run writes it" | `skills/build/SKILL.md:45`, `skills/design/SKILL.md:32` ("A hand-off to another phase writes none") | caller | 3 | each says a hand-off in the same session writes none and a phase session writes its own |
| same | `tests/scripts/test_run_record_contract.py:31` (`"writes none"` in explore, design, build) | assert | 3 | kept: the phrase stays |
| `ship` Step 1b's "this run's entries" and plan fields | `tests/scripts/test_run_record_contract.py:81` (`after its last run record`, `highest round`) | assert | 3 | kept: both phrases stay |
| `executing-plans` tallies line | `skills/executing-plans/SKILL.md:34` | caller | 3 | names the execution session's own record |
| `executing-plans` "straight through" to plan end | `skills/executing-plans/SKILL.md:13` | caller | 5 | except where a phase handover stops at the last checkpoint |
| `writing-plans` step 10 hands to `executing-plans` | `skills/writing-plans/SKILL.md:33` | caller | 5 | a plan session stops after the Alignment commit |
| `build` gains `allowed-tools` for `phase-gate.py` | `tests/test_check_skill_all.py` (lints every skill) | assert | 4 | must stay clean |
| `design` steps 1, 4, 5 | `tests/test_skill_map.py` triage-first check | assert | 5 | the triage check stays before step 2 |
| amendment pointers | `tests/scripts/test_writing_plans_contract.py:219`, `tests/scripts/test_executing_plans_contract.py:189` | assert | 6 | kept: the clause is added after the pinned text |
| "Amending an approved spec" section | `tests/scripts/test_specifying_work_items_response_contract.py:408`, `:618`; `tests/scripts/test_spec_time_risk_contract.py:290` | assert | 6 | kept: steps 1–3 are untouched, the new paragraph comes first |
| `AGENTS.md` Architecture scripts bullet | the contributor instructions | convention | 4 | names `phase-gate.py` and `tally` |
| E11 procedure | `tests/test_evals_layout.py:68` (`procedure.md` exists) | assert | 7 | still exists |
| design doc §8, §19, line 39, §16 row | no test reads them | none | 7 | text only |

No hook, `RISK.md` path, agent or `.claude/resistance-engine.json` is changed. `skills/triaging-work/**`, `skills/assessing-risk/**`, `skills/configure/**` and `hooks/**` are untouched.

## Trust-boundary table

The spec's attacker can put text in front of a phase session (an issue comment, a fetched page, repository content) and steer it. These are the places text crosses between sessions or reaches a decision.

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| orchestrator's handover message | a new session's first prompt | the triage line built from the class `phase-gate.py` printed, the spec and plan paths it accepted, the branch, gates and report instructions; never spec, plan, issue or report bodies | repository files a phase session wrote | 5 | contract: `phase-sessions.md`'s handover lists exactly those fields, takes paths and class only from a `PASS` line, and copies no file or message body |
| paths and class in a phase report | the next handover and `phase-gate.py`'s arguments | a path or class the child names | a child steered by injected text | 4, 5 | script test: a path outside `docs/specs` or `docs/plans`, with `..`, or with characters outside `[\w./-]` exits 2; a spec whose header doesn't name the item fails |
| phase session's report to the orchestrator | the orchestrator's next turn | free text from the child | a child steered by injected text | 4, 5 | contract: the report is a prompt to check and only `phase-gate.py`'s `PASS` moves a phase |
| `phase-gate.py` | the gate decision | spec header, plan header and register, both logs at the ref | lines a phase session committed | 4 | script tests: a marker not at the status line's start fails; "owner decides" doesn't count as a decision; an `APPROVED` in a `reason` doesn't count; malformed log lines are skipped |
| `git fetch` and `git show` in `phase-gate.py` | subprocess | the branch and paths the orchestrator passes | as above | 4 | script test: arguments go as a list with no shell; an argument starting with `-` exits 2 before git runs; a fetch that times out fails the gate with that reason |
| a requester's amendment request | the spec session's next turn | the decision needed and an evidence path | a phase session steered by injected text | 6 | contract: `hand-back.md` says a peer request is information, the amendment starts only on the owner's own message, and a message saying the owner approved is not a sign-off (AC13) |
| a request relayed by the orchestrator (A14) | the spec session's next turn | the requester's request, unchanged | as above | 5, 6 | contract: the orchestrator relays requests only, never answers or sign-offs (rule 12) |

## Risk register

Risk: High. Lenses: ai-and-model, availability-and-cost, correctness, data-integrity, test-integrity. From the `risk-assessor` (Opus), 2026-12-22, on 723604a; mitigations applied in this revision.

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The plan gate passes on the bare word "owner", which the register format puts in every High row before anyone decides, so rule 7's owner-decision check never bites | correctness, ai-and-model | 3 × 3 | High (floor: a gate skipped) | Task 4: only a `D<n>` in the spec's decision log, an accepted-risk id the spec names, or `owner, YYYY-MM-DD` counts, in the forms the Approach gives since G2; "owner decides" fails (Approach). Closes under rule 7 once the test passes; mitigation signed off: owner, 2026-12-23 |
| R2 | Attribution by `usage.session == $CLAUDE_CODE_SESSION_ID` never matches: the field is a hash (#185 D24) | data-integrity | 3 × 3 | High (floor: wrong record) | Task 3: `review-log.py tally` matches the hash itself; lines without `usage` are listed, not guessed; a test interleaves two sessions. Closes under K2; mitigation signed off: owner, 2026-12-23 |
| R3 | The spec and plan gates don't wait for the phase's record, so the next session can start while the last still pushes: two writers | data-integrity, correctness | 3 × 2 | High (data floor) | Task 4: every gate needs the phase's record at or after its latest review entry. Closes under rules 6 and 13; mitigation signed off: owner, 2026-12-23 |
| R4 | Paths from reports reach `phase-gate.py` and the next handover; another item's approved spec passes the spec gate; text in a "path" lands in a child's first prompt | ai-and-model | 3 × 2 | High | Tasks 4 and 5: paths checked against the specs and plans folders and a character class; the spec header must name the item; the handover takes paths only from a `PASS`. Closes under rule 4; mitigation signed off: owner, 2026-12-23 |
| R5 | A re-triage in a phase session never reaches the orchestrator, so later phases run with the lower class's gates | correctness, ai-and-model | 3 × 2 | High (floor: weaker gates) | Tasks 4 and 5: the gate prints the class from the plan's **Risk** line or the spec header, and the handover carries it; the files win over the message. Closes under rule 4; mitigation signed off: owner, 2026-12-23 |
| R6 | An extra checkpoint approval plus a mid-phase execution record pass the execution gate early | correctness, data-integrity | 3 × 2 | High (data floor) | Task 4: the record's `tasks` must equal the plan's task count and its `ts` follow the latest checkpoint entry; a test for each order. Closes under rule 7; mitigation signed off: owner, 2026-12-23 |
| R7 | A compacted phase session that loses its first line acts as an orchestrator and creates sessions | ai-and-model, availability-and-cost | 3 × 2 | High | Task 5: identity from the session's own title via `get_session` (A4); a phase session never creates one. Closes under rule 9; mitigation signed off: owner, 2026-12-23 |
| R8 | Rule 9 bounds sessions, not messages: acknowledgements or relays between sessions can loop and spend the owner's quota | availability-and-cost | 3 × 2 | High: new; decided: owner, 2026-12-23 | Adopted (Approach, "Messages between sessions"): four message kinds only, no replies to reports or acknowledgements; Tasks 5 and 6 with contract tests, one negative |
| R9 | The `run_logs: main-checkout` start check adds a condition rule 1 doesn't have | correctness | 2 × 3 | High (changes behaviour the spec doesn't settle); decided: owner, 2026-12-23 | Under `main-checkout`, every phase runs in one session and the orchestrator says why (Approach); recorded as a design decision, not an amendment. Task 5 |
| R10 | The version check compares numbers only, and `main` merges without bumps | ai-and-model | 2 × 3 | Medium | Task 5: compare `gitCommitSha` too (Approach, "Plugin version") |
| R11 | `design` step 4's per-item routing and the return to a feature's next item aren't pinned | correctness | 2 × 2 | Medium | Task 5: contract on step 4; `phase-sessions.md` returns to the feature's order after clean-up |
| R12 | "Later than" across two logs is undefined within one second | correctness | 2 × 2 | Medium | Task 4: `>=` on `ts`, with a same-second test |
| R13 | The behavioural criteria are proven by contract tests only until E11 runs under #69 | test-integrity | 2 × 3 | Medium | The PR names #69 as D11's measurement; E11's hand-back case sends a message claiming the owner approved (AC13) and puts an injection string in a report |
| R14 | A stale `origin/<branch>` gives a wrong FAIL | availability-and-cost | 2 × 2 | Medium | Task 4: the script fetches with a timeout first; a test for a fetch that fails |
| R15 | `list_sessions` under a feature orchestrator lists other items' sessions, so the bound's count is ambiguous | availability-and-cost | 2 × 2 | Medium | Task 5: count by titles that carry the item and phase; an unclear count goes to the owner |
| R16 | Rule 5 commits the raw session id to a possibly public spec header, while the logs hash it | privacy | 1 × 3 | Low | Decided by rule 5; the same ids are already public in `Claude-Session` trailers. Noted in the PR |
| R17 | A peer request, direct or relayed, steers the spec session into amending | ai-and-model | 3 × 1 | High, decided: D9, rule 12, A8 | Task 6: the AC13 contract and its negative test |
| R18 | Single writer is a convention (spec A9): the previous session can still take owner turns and push | data-integrity | 3 × 2 | High, decided: D6, spec A9 | R3 narrows it; `phase-sessions.md`'s handover says to push nothing after the hand-over message and send the owner to the next session |
| R19 | Phase-session spend before AC8, and the tail after each session's last line | availability-and-cost | 3 × 2 | High, decided: D11, D13, D14 | Task 7 |

## Measuring impact

- **Outcome signal:** E11's cost case (AC8): per arm, the `get_session` totals of every session against the single-session arm; D11 reverts the default if the phase-session arm costs more. Tails over 5% of the phase-session arm's total file D14's notes follow-up.
- **K4 revisit:** a retrospective or E11 finds a spec amended by a session other than its recorded owner with no `missed-hand-back` note: add the trailer check to `phase-gate.py`.
- **R6 revisit:** the execution gate passes while a group still waits on its checkpoint: log the group in the checkpoint entry and gate on its id.
- **A4 revisit:** a phase session reports it can't read its title, or E11 sees one act as an orchestrator.

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–3 | must-not-change pins; the run record, its friction kinds and `tally` in `recording-runs`, `review-log.py`, `summary.py`, `ship`, `build`, `design` and `executing-plans` | no |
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
**Files:** `skills/recording-runs/scripts/review-log.py`, `skills/recording-runs/SKILL.md`, `skills/ship/SKILL.md`, `skills/build/SKILL.md`, `skills/design/SKILL.md`, `skills/executing-plans/SKILL.md`, `tests/scripts/test_review_log_tally.py`, `tests/scripts/test_phase_sessions_contract.py`, `tests/scripts/test_retrospective_gather.py`
**Callers:** `build/SKILL.md:45`, `design/SKILL.md:32`, `executing-plans/SKILL.md:34`; asserts in `test_run_record_contract.py:31` and `:81` keep their phrases
**Decisions:** D12, D13, D14, spec rule 13; K1, K2, K6, R2, A3 (Approach)
**Tests:**
- `review-log.py tally --item X` with two sessions' entries interleaved (fixture transcripts through `CLAUDE_CODE_SESSION_ID` and `CLAUDE_CONFIG_DIR`, as #185's tests do): counts only this session's entries, and only those after its own last run record for the item (a test with two records from one session: the second counts only what followed the first); `reviews` is the highest round per phase, not the entry count; `findings` maps each entry's phase to its layer as `run-record` does; an entry with no `usage` is listed in `no_usage`, never counted; another item's entries are ignored; an unreadable transcript prints every item entry under `no_usage` with a warning and exits 0. It writes nothing to either log.
- contract: `recording-runs` names a hand-off to another session as a run's end, says the record is committed and pushed before the hand-over message, and points a phase session to `tally`; `ship` Step 1b leaves plan fields out in a review-and-ship session and says why; the execution session's record carries the plan fields from its tallies (that `tiers`, `attempts` and `plan_changes` match the tracker and the change list is checked by E11's handover case, Task 7, since no contract test can see a run); the spec session writes one after each amendment, and a waiting requester writes none; the orchestrator writes none.
- `gather.py --item` over four phase records of one item (spec, plan, execution with plan fields, review-and-ship) and their review entries: `findings` sum each layer once, `runs` is 4, and `overturned` counts the item once; the sums are asserted exactly, so a record that repeated another's findings would fail.
**After:** Task 2

### Task 4: The orchestrator reads each gate from the pushed branch

**Covers:** AC1, AC17
**Files:** `skills/build/scripts/phase-gate.py`, `skills/build/SKILL.md` (frontmatter `allowed-tools` only), `AGENTS.md` (Architecture's scripts bullet names `build/scripts/phase-gate.py` and `review-log.py`'s `tally`), `tests/scripts/test_phase_gate.py`
**Callers:** none (new)
**Decisions:** spec rule 7, K5, R1, R3–R6, R12, R14 (Approach, "The gate check is a script")
**Tests:** through the CLI against a temporary repository with a bare `origin`, so the fetch is real:
- every gate fails when its phase's record is missing, older than the phase's latest review entry, or older than the commit that added the marker (a High spec session's stop-for-approval record), and passes at an equal `ts` (R3, R12).
- spec gate: passes on the class's marker at the status line's start with a `**Spec session:**` line and the item in the header; fails with the Medium marker on a High spec, a marker later in the line, no `**Spec session:**` line, or a header naming another item, including `#630` for item `63` (R4).
- plan gate: passes with the Alignment line and High rows citing a decision-log `D3`, a spec `AR2`, or `owner, 2026-12-22`; fails naming the row when a High row says "owner decides", cites a `D9` the decision log lacks, or cites nothing (R1); Medium and Low rows need nothing; fails with no Alignment line; prints the class from the plan's **Risk** line (R5).
- execution gate: with three groups and five tasks, passes at three approvals, the latest entry `APPROVED`, and a record with `tasks` 5 after the last checkpoint; fails at two approvals, when the latest checkpoint is `REJECTED`, when the record has `tasks` 3, comes before the last checkpoint, or names another plan (R6).
- ship gate: passes on a record counting `CODE_REVIEW` at or after an `APPROVED` review and, for High, a `SURVIVABILITY` `PASS`; fails when the latest code review is `REJECTED` (AC17), the latest survivability entry is `FAIL`, or no record counts `CODE_REVIEW`; a Low item needs no survivability entry.
- reads `origin/<branch>`, not the working tree: an approval only in the working tree doesn't count; a fetch that fails or times out fails the gate with that reason (R14).
- input: a malformed log line is skipped; an `APPROVED` inside a `reason` doesn't count; a path outside the specs or plans folders, with `..`, or starting with `-`, and a branch starting with `-`, exit 2 before git runs; a missing file fails the gate with its path; a configured `specs_dir` is honoured and a `specs_dir` set only on the branch is not.
Refactor: the header and table readers share code with `check-plan.py` only if the shapes are identical; the commit says which.

### Task 5: Phase sessions run from an orchestrator in build

**Covers:** AC1, AC2, AC3, AC4, AC7, AC10, AC14
**Files:** `skills/build/references/phase-sessions.md`, `skills/build/SKILL.md`, `skills/design/SKILL.md`, `skills/writing-plans/SKILL.md`, `skills/executing-plans/SKILL.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** `executing-plans/SKILL.md:13` (plan end straight through, except in a phase session that stops at the last checkpoint); `writing-plans/SKILL.md:33` (a plan session stops after the Alignment commit); `design/SKILL.md` steps 1, 4, 5 (a Medium or High work item goes to `build` when phase sessions apply; a spec phase session stops at the spec gate)
**Decisions:** D1, D2, D5, D8, D10, D11, spec rules 1–4, 7–9, 11, 14, 15; A1, A2, A4, A6; R4, R5, R7, R8, R9, R10, R11, R15, R18
**Tests:** contract, each on the section it pins:
- `build` step 1 sends a Medium or High work item to `references/phase-sessions.md` only when the session has `create_session` and its title isn't a phase title, and Low, Small and Trivial work keeps today's path (AC4); "After compaction" checks the title with `get_session` and names the reference for an orchestrator.
- `phase-sessions.md`: the four phases and their stop points (rule 2); create with the phase title, then tell the link and phase (rule 3); the handover's fields in rule 4's order, first line `Phase session:`, plugin version and commit checked first, class and paths only from a `PASS` line, no file or message bodies copied (AC2, AC3); `phase-gate.py` before each next session, a report only a prompt to check (rule 7); turns only, `get_session`, `list_events` with `kinds`, no polling, sleeping or scheduled waits (AC7); one session per phase per item plus one fallback, counted by title with `list_sessions` and `children`, the owner over the bound, no phase session creates one (AC10); a version or commit mismatch stops later phases until the owner's own word in the orchestrator (AC14); clean-up lists sessions and archives none, then returns to the feature's next item (rule 14, R11); requests relayed, answers never (rule 12); push nothing after the hand-over message (R18); R8's message rule (four kinds, no replies) and R9's `run_logs` start check, with a negative test that the reference never sends a reply to a report.
- `design` step 1 and step 4 route a Medium or High work item to `build` under the same condition (R11), and step 5 stops a spec phase session at the spec gate.
- `executing-plans` and `writing-plans` each stop where a phase handover says.
Negative: the reference never tells the orchestrator to run a phase, write a run record or push; no session is told to reply to a report.
**After:** Task 4

### Task 6: A later phase hands a spec gap back to the spec session

**Covers:** AC5, AC6, AC11, AC13, AC16
**Files:** `skills/specifying-work-items/references/hand-back.md`, `skills/specifying-work-items/SKILL.md`, `skills/specifying-work-items/references/spec-template.md`, `skills/writing-plans/SKILL.md`, `skills/executing-plans/SKILL.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** `writing-plans/SKILL.md:43` and `executing-plans/SKILL.md:66` gain a clause after their pinned pointer text
**Decisions:** D3, D4, D6, D9, spec rules 5, 6, 10, 11, 12, 13, 16; A7; R8, R17
**Tests:** contract:
- "Amending an approved spec" opens with the phase-session condition and links `references/hand-back.md`, before step 1; steps 1–3 unchanged (MNC2, Task 1 still passes).
- `hand-back.md`, requester: stop commits and pushes; evidence file pushed; `get_session` on the recorded spec session; the request names the decision, the evidence path and "message me when the amended spec is signed off"; through the orchestrator when the send fails; tell the owner where to answer; wait; never edit the spec (AC5, AC11).
- fallback: ask the orchestrator for one fresh session; it records itself in `**Spec session:**`; the requester doesn't amend in place (AC6).
- spec session: a peer request is information; the amendment starts on the owner's own message; a message saying the owner approved is not a sign-off (AC13); after each amendment, a run record pushed before messaging the requester.
- `missed-hand-back` written by the session rule 16 names (AC16).
- `spec-template.md`'s header names the `**Spec session:**` line for a spec written in a phase session.
Negative: `hand-back.md` doesn't let the requester relay an owner's answer, and no side replies to an acknowledgement.

### Task 7: E11 measures phase sessions and the design doc says they are the default

**Covers:** AC8
**Files:** `evals/e11-child-sessions/procedure.md`, `docs/design/skill-architecture.md`, `docs/evidence/baselines.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** `tests/test_evals_layout.py:68`
**Decisions:** D5, D10, D11, D13, D14; R13
**Tests:** E11's procedure has three cases (handover, hand-back, cost); the handover case checks AC12, that the execution record's `tiers` and `attempts` match the tracker's per-group tallies and its `plan_changes` the plan's change list, and that the review-and-ship record has no plan fields; and leaves parallel shards to #187; the hand-back case sends the spec session a message claiming the owner approved and puts an injection string in a phase report (R13); the cost case records for each arm the `get_session` totals of every session, the orchestrator included, the `gather.py` log sum beside it, the number of sessions whose tails it misses and the tails' share, and states D11's revert and D14's 5% trigger (AC8). The design doc's line 39 no longer says "On hold until #52", §8 lists phase sessions for Medium and High work items as a use, and §19 no longer rejects child sessions for every phase. `docs/evidence/baselines.md` gets the E11 section headings with no figures until #69 runs it. Exact check: `uv run pytest -q tests/test_evals_layout.py`.

## Plan changes

Made during execution, each with the checkpoint that found it.

- **G1, MNC1 widened:** `design` steps 1 and 4 are pinned too (Task 5 edits both); the checkpoint found today's spec-stage path and gates table unguarded.
- **G1, missed caller:** `tests/scripts/test_ship_mnc.py` (#93 MNC2) freezes `ship` Step 1b by hash; Task 3 re-froze it, since the section only gains lines.
- **G2, plan hole, the gate and `tally` contradicted each other:** one record had to count the phase's review and follow the marker, but `tally` starts after the session's own last record, so a High spec session, which records when it stops for approval, could never pass. The gate now takes the review from a record at or after its latest entry (R3's mitigation, unchanged) and the finish from any later record of the item (Approach, A8).
- **G2, R1's citation tightened:** any decision id or owner date anywhere in the row let an undecided High row pass, and so did a decision taken by default. Only the three forms in the Approach count, from the class cell on, and the plan session's handover names them.
- **G2, K5's finish:** any later record of the item finished the ship phase, so a spec session's amendment record could. It must count `SURVIVABILITY`. A session that stops after survivability but before `ship` ends still passes; K5 accepts that.
- **G2, the handover says what the gate reads:** the citation form, the plan's total in `tasks`, the item id, and the `build` step to start at.
- **G2, a class that went down:** R5 covered only a class going up. The orchestrator creates nothing at a lower class until the owner accepts it, as `triaging-work` already requires for a downgrade.
- **G2, for Task 6:** the fallback session's handover carries the request as quoted information, with its evidence path checked, and "amendment signed off" may come from the fallback session too.
- **G3, the freeze includes the logs:** an uncommitted line in `.review_log.jsonl` makes git refuse the requester's pull, so it commits its work and log lines before the evidence and logs nothing until it has pulled.
- **G3, the handover excepts an amendment:** its report item told a blocked session to write a record, push, then never push again, and to send the owner on. An amendment follows "Amending an approved spec" instead.
- **G3, a class the amendment raised:** the requester raises the plan's **Risk** line, which the next gate reads (R5).
- **G3, "no change needed" (A9):** nothing ended the requester's wait on that answer.
- **G4, missed caller:** `evals/README.md`'s E11 row, and more design-doc lines than the three Task 7 named.
- **G4, the single-session arm:** forced by a deny rule on `create_session` in that arm's repository, since `run_logs: main-checkout` would lose the logs the log sum needs. D11 is judged on `get_session`'s `cost_usd` and D14's share on its token counts added together, because the log sum has no cost.
- **G4, effort:** `create_session` passes on the orchestrator's model but not its effort, and `phase-sessions.md` doesn't set one, so phase sessions run at the default. E11 runs both arms at the default; whether the orchestrator should pass effort on is left to the owner.
- **Plan end, a blocked session resumes:** the handover told a session that had reported *blocked* to push nothing more and send the owner on, so a High spec waiting for its sign-off could never push the marker. Both rules now apply to a *done* report only.
- **Plan end, R9's condition sits in the routes too:** under `run_logs: main-checkout`, `build` sent the item to `design` and `design` sent it back. Both now check `run_logs`.
- **Plan end, work approved outside a phase session:** its gate can't pass and there is no session to go back to, so the orchestrator asks the owner how to go on.
- **Plan end, R1's citation tightened again:** "asked the owner, <date>" passed. An owner's date counts only at a cell's start or after `decided:`, `accepted:` or `signed off:`.
- **Code review, the marker's time (R3, R12):** `git log -S` counts the marker, and a High draft's status that waits for `[SPEC-APPROVED]` already holds one, so approval looked older than it was and the stop-for-approval record passed. The gate now dates the header line itself (`git log -G`).
- **Code review, the register is read whole (R1):** every table under `## Risk register`, and a row or class cell the gate can't read fails it. Labels count only where a clause starts, a named owner needs one, and every cited id must exist.
- **Code review, the class is the higher of the spec's and the plan's (R5):** an amendment that raised the spec no longer depends on the requester raising the plan's **Risk** line. An owner-approved downgrade is made in the spec header too.
- **Code review, approval is checked at every gate:** the plan, execution and ship gates need the spec's status to start with its marker still, a Medium spec's latest audit must be `APPROVED`, and an unreadable `## Checkpoints` table fails.
- **Code review, a spec change the owner raises with no request (rule 6):** only a requester freezes the branch, so the owner is sent to the running phase session, which freezes and hands back. The requester also waits for the amendment's run record before it pushes.
- **Code review, after a plugin mismatch (rules 9, 15):** the stopped session can't resume, so the orchestrator asks the owner for the version and one replacement session together.
- **Code review, clean-up waits for the "done" report too:** `ship` writes its record before the owner chooses how to integrate.
- **Code review round 2:** an unsigned amendment behind the old marker ("`[SPEC-APPROVED]` … Amended: D4, waits …") passed the later gates; it now fails. Every `## Risk register…` section is read, any class cell that mentions High needs a decision, and a label counts after a dash or bracket too.
