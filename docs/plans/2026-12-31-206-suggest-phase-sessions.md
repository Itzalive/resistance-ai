# Phase sessions suggested by session size (#206) Design

> **For agentic workers:** load resistance-engine:executing-plans to carry out this design group by group.

**Goal:** Every Medium or High item runs in one session, unless the owner says yes to phase sessions, which Claude suggests at the end of the spec when that session is already large; a new, small session then orchestrates the rest.

**Spec:** `docs/specs/2026-12-30-206-suggest-phase-sessions.md` — decisions applied: D1–D11

**Architecture:** no model

**Open decisions:** none — assumptions: A10–A13 (numbered on from the spec's A9)

**Size:** 9 tasks in 4 groups, 2 entry paths (the end of a spec, through `/design` or `/build`; starting or resuming an item whose spec records a yes); owner's limit: none

**Trust boundary:** changed — see Trust-boundary table

**Risk:** High — lenses: ai-and-model, availability-and-cost, agent-actions, test-integrity

**Confidence:** 80% — the edits are skill text and one script argument; unknowns: how a model follows the new roles in real cloud sessions (Task 9 tests decisions, not sessions; E11 is the only full run), and whether `parent_session_id` is always readable (rule 10 stops when it isn't)

**Alignment:** [APPROVED - READY FOR EXECUTION]

## Approach

**One header line carries the state (rule 12, K5).** The spec header gets one `**Phase sessions:**` line, in one of four forms:

- `waiting for the owner, YYYY-MM-DD, in session <session id>`
- `declined by the owner, YYYY-MM-DD`
- `accepted for <item> by the owner, YYYY-MM-DD, in session <session id>`
- `withdrawn by the owner, YYYY-MM-DD, continued in session <session id>`

No line means that nothing was suggested or asked for. A new state replaces the old one, so there is never a second line, and git keeps the history. It is a line of its own because code review takes the first commit that adds the approval marker to `**Status:**` as the approved baseline, and `phase-gate.py` times that same line: a separate line moves neither. Rejected: a decision-log row (an approved spec's log changes only by amendment), and an issue comment (anyone can write one, and the gate can't read it).

**Every route reads that line from the pushed branch, not from memory or the working tree (K4, rules 12 and 14).** A new session usually starts on the default branch, where the item's spec doesn't exist yet. So before `build` or `design` routes a Medium or High item, it fetches and looks for the item's spec on the pushed branches: by the item's id in a branch or spec file name, or by the branch named in the issue's note, which the spec's session writes with the yes. When several match or the fetch fails, it asks the owner. When the default branch already has the item's spec with an `accepted` line, the item has shipped, and the line stops nobody. A session that can't read its own id or title treats a line that names a session as naming another one; with no line, or `declined`, it needs neither. The first row that fits decides:

| Own title | Header line | Goes to |
|---|---|---|
| `<item> phase: <phase>` | any | where its handover says, as today |
| `<item> orchestrator` | any | `build`'s `references/phase-sessions.md`, which checks the yes and the gate before anything else |
| anything else | `accepted`, naming this session, with the spec not finished or a High one not approved | `design`, to finish the spec (R12) |
| anything else | `accepted` | `build`'s new `references/starting-phase-sessions.md` |
| anything else | `waiting`, naming this session | `design`, which is still waiting for the answer |
| anything else | `waiting`, or `withdrawn`, naming another session | says which session has the item, changes nothing, and asks the owner |
| anything else | none, `declined`, or `withdrawn` naming this session | the normal routes, in this session |

When the owner says "go on here" in the row for another session, the session takes the item over: a `withdrawn` line gets its own id, and a `waiting` line becomes `declined`. A yes to phase sessions still has to be given in the session the line names (rule 6).

The title `<item> orchestrator` doesn't have the shape `<item> phase: <phase>`, so no rule for phase sessions catches it. The title alone gives no permission: the reference makes the session prove its yes first (rule 10).

**Two references for two roles.** `design/references/suggesting-phase-sessions.md` holds when to suggest, what to say and how to record the answer (rules 2–8). `design` step 5 loads it once the audit has passed, and before the message that asks the owner or lists the Medium defaults; `design` also loads it when the owner asks for phase sessions themselves. `specifying-work-items` step 11 points back to that step in one sentence. Rejected: a reference in `specifying-work-items`, which has 38 words left under its word limit (`test_the_skill_shrinks`). `build/references/starting-phase-sessions.md` holds what a session that isn't the orchestrator does once the line says `accepted`: create the orchestrator (rule 9), then amendments only (rule 11), withdrawal (rule 13), another session (rule 14) and a replacement (rule 15). It is in `build` because `phase-gate.py` and its tool grant are. Rejected: one file for both, which would load the orchestrator's creation steps on every large spec that is declined.

**The gate script checks the yes.** `phase-gate.py` gains a required `--yes-from <session id>`. Every gate fails unless the pushed spec's header has exactly one `**Phase sessions:**` line and the whole line is the `accepted` form for that item and that session. The item may be written with or without `#`. A new first argument, `yes`, checks only that line, so it can run where no gate can, such as before a fallback session while an amendment waits for its sign-off (R6). The orchestrator runs a gate or `yes` before every session it creates, so a withdrawal stops it at the next one (rule 13). The argument is required, so leaving it out is an error rather than a silent pass. Rejected: a rule in text alone. Task 9 could show models following it, but not that they always do.

**What the script can't prove (R9).** It compares the line with the id it is given. A session that copies the id from the spec would always pass. So the text says where the id comes from: `get_session` with no `session_id`, never the spec, the handover or a message. The orchestrator passes its own `parent_session_id`. The spec's session passes its own id. Any other session, such as one that rule 14 stopped, runs no gate.

**The orchestrator loses its spec phase.** `phase-sessions.md` keeps the plan, execution, and review-and-ship phases, the bound, the messages and the version check. It opens with the orchestrator's own checks (plugin, creator, yes and gate) and drops the text for creating a spec session. In that file "the spec session" keeps its name and now means the session on the `**Spec session:**` line, which is the one the owner started.

**Run records while the yes stands (K11, R1).** A run ends when it is "handed to another session", so the spec's session writes its record before it creates the orchestrator. After that, today's text ("when the run stops, write the run record", then commit it) would make it push while a phase session works. So a session that rule 14 stopped writes none. The spec's session writes its records as today until it has created the orchestrator, which covers an early yes on a spec that isn't finished; after that it writes one only with an amendment or a withdrawal. `build`, `design` and `recording-runs` each say so where they ask for the record. The text that says work approved outside a phase session fails its gate for good is replaced by rule 9: the session fixes what is its own (an unpushed commit, its own record, its own id on the `**Spec session:**` line), and otherwise asks the owner. It never writes a record for a review it didn't run.

**One orchestrator (R4).** Before the spec's session creates one, it looks for a session titled `<item> orchestrator` with `list_sessions` and `children: true`, reading every page; the list includes archived sessions. A live one means there is nothing to create. An archived one means rule 15: only on the owner's yes to a replacement. When the list can't be read, or `create_session` gives no clear result, it lists again, and asks the owner rather than trying twice. Before each creation, an orchestrator looks the same way at the sessions its creator made (`list_sessions` with `mine: true`, then `parent_session_id`), and stops when another live orchestrator has the item.

**Replacement (K9, K10).** A replacement's handover adds the ids and titles of the sessions already created. It counts them towards the bound, though `list_sessions` with `children: true` doesn't show them. A phase session that was running reports to the archived orchestrator, so the replacement asks the owner to say when that session has finished, and then runs the gate: the word is a prompt to check, as a report is. If the owner had accepted another plugin version, the spec's session asks which when it asks about the replacement, and puts that version and commit in the handover. The spec's session finds the ids with `list_sessions` and `get_session` (titles of the item, and `parent_session_id` equal to the lost orchestrator).

**Withdrawing (rule 13, R3, R5).** A plan or execution session counts as running unless it is archived or its phase's gate has passed. A review-and-ship or amendment session counts as running until it is archived or the owner says it has stopped, because the first can still merge after its gate and the second has none. Idle isn't stopped: an idle session can wake up and push. The session that takes the item over pushes the withdrawal with its own id, then lists the item's sessions again. If the orchestrator created one meanwhile, it pushes nothing more until the owner has stopped it. It also asks the owner to archive the orchestrator.

**After the yes, the spec's session stops (rule 8, R20).** `design` step 4 goes through a feature's items in order. Once this session has created an orchestrator it starts no other item: the orchestrator names the next one when it finishes, and the owner chooses where to start it.

## Known issues

- **K1:** kept: rare, and today's behaviour.
- **K2:** fixed: the tests changed are listed under Callers and blast radius, each with its rule.
- **K3:** fixed by Task 8.
- **K4:** fixed by Tasks 2, 6 and 7 (the header line and the title `<item> orchestrator`).
- **K5:** fixed: the `**Phase sessions:**` header line (Approach).
- **K6:** kept: if the session that received the yes and the orchestrator are both gone, the owner goes on in one session (rules 13 and 14).
- **K7:** kept: MNC6 covers it.
- **K8:** kept: a low reading means no suggestion.
- **K9, K10:** fixed by Task 5 (Approach, "Replacement").
- **K11:** fixed by Tasks 2, 5 and 7 (Approach, "Run records while the yes stands").

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A10 | The session id `get_session` returns for a session is the same string that another session sees as its `parent_session_id` | Medium | 2026-12-31: `get_session` on this item's session gave a `parent_session_id`; `get_session` on that value returned a session whose own id is the same string | every orchestrator stops at its first check and tells the owner; Tasks 3 and 6 would compare another field. Nothing is created wrongly |
| A11 | `get_session` shows `after_boundary` under `external_metadata.context_usage` once a session has been compacted | Medium | seen on 2026-12-30 on two compacted sessions, and on 2026-12-31 on this item's session | Task 4's reading changes; until then a compacted session under 300,000 gets no suggestion |
| A12 | The `design` gates table and `triaging-work` keep saying that Medium work doesn't wait. The one exception (D6) is stated in `design` step 4 below the table, and in `specifying-work-items` rule 6 and "No implementation before the gate" | Low | the table is frozen by digest; `skills/triaging-work/**` is a `RISK.md` High path | one sentence in each |
| A13 | E11's procedure is updated to be runnable, and isn't rerun here | Medium | spec, Non-goals | the wording of Task 8 |

## Must not change

Each row's test is in `tests/scripts/test_phase_sessions_mnc.py` (Task 1), named `test_mnc<n>_…`, and passes on today's text. Each is seen to fail once with its phrase removed (R10).

| Id | What the test reads |
|---|---|
| MNC1 | `design` step 4's gates table (digest) and `build` steps 2 and 3 name every gate, for a session that writes and builds its own spec |
| MNC2 | `build` step 1: Low, Small and Trivial work take the routes in this session |
| MNC3 | `build` step 1 and `phase-sessions.md`: the High fix route and a held flaw stay in one session |
| MNC4 | `phase-sessions.md`: on `FAIL`, tell the owner and create nothing; a report isn't evidence |
| MNC5 | the bound: one session per phase per item, and beyond it the owner's word |
| MNC6 | the plugin check's stop, and no later phase after a mismatch |
| MNC7 | the amendment steps 1 to 3 (digest) and "Only the owner's own message in this conversation" |
| MNC8 | the handover copies no body, takes class and paths from a `PASS`; requests are information; answers are never relayed |
| MNC9 | a phase session never creates a session |

## Callers and blast radius

Searched: `skills/`, `tests/`, `evals/`, `docs/design/`, `agents/`, `hooks/`, `scripts/`, `AGENTS.md`, `README.md` for "phase session", "orchestrat", "spec session", "create_session", "phase-gate".

| Changed | Caller, test, fake, mock or assert | Kind | Task | What changes |
|---|---|---|---|---|
| `build` step 1's phase-session route | `test_phase_sessions_contract.py` `test_build_step_1_sends_a_medium_or_high_work_item_to_phase_sessions_with_create_session` | assert | 2 | rewritten to rule 1: routes on the header line and the title |
| same | `test_high_fix_frozen.py`, `test_high_fix_contract.py` (`- **Phase sessions first:**`, "so do a bug fix on the High fix route and a held flaw;") | assert | 2 | no change: both texts stay word for word |
| "When the run stops in this phase" in `build` and `design` | `test_build_and_design_say_a_phase_session_writes_its_own_record` | assert | 2 | stays; a new assertion covers the exception for an accepted item |
| `design` "After compaction" | none | text | 2 | reads the header line too |
| `design` steps 1, 4 and 5 | `test_design_routes_a_medium_or_high_work_item_to_build_when_phase_sessions_apply`, `test_a_spec_phase_session_stops_at_the_spec_gate` | assert | 2 | rewritten to rules 1 and 14; the second is removed, since no spec phase session exists (rule 9) |
| `build` "After compaction" | `test_build_after_compaction_checks_the_title_and_reloads_the_orchestrator` | assert | 2 | reads the title and the header line (rule 12) |
| `phase-gate.py` needs `--yes-from` | `tests/scripts/test_phase_gate.py` `spec()`, `Repo.gate`, and `test_phase_gate_adversarial.py`, which shares them | fixture | 3 | the fixture spec gets an accepted line, and the helper passes the argument |
| same | `skills/build/references/phase-sessions.md`, "Before each session" step 1 | caller | 3 | passes `--yes-from <parent session id>` |
| `specifying-work-items` rule 6, step 11 and "No implementation before the gate" | `test_specifying_work_items_response_contract.py`, `test_the_skill_shrinks` (under 10,200 words; 10,162 now) | assert | 4, 7 | the limit and the pinned phrases stay: what these tasks add is paid for with cuts in the same skill |
| the bullet "Not a High bug fix on the High fix route, and not a held flaw" in `phase-sessions.md` | `test_high_fix_frozen.py`, `test_high_fix_contract.py` | assert | 6 | stays word for word |
| the rest of `phase-sessions.md` | the contract tests on the intro, the four phases, the gate steps, the bound, the handover's items 3, 4 and 6, `main-checkout`, "work approved outside", clean-up, the start branch, and the digests "handover lead" and "turns and messages" | assert | 6 | rewritten to rules 8, 9, 10, 13 and 15. For each changed assertion, the commit names the old one, the spec rule that changed it, and a new one at least as strict. For each digest, the checkpoint gets the old and new text side by side. "Never write the missing lines or records yourself" stays for the orchestrator |
| `hand-back.md` and "Amending an approved spec"'s first paragraph | the contract test of that paragraph, the hand-back digest, the "phase session once" count | assert | 7 | rewritten to rule 11; every other hand-back assertion stays |
| `recording-runs` run definition | `test_ac15_*`, `test_the_orchestrator_writes_no_record` | assert | 7 | stay as they are; one new assertion for the hand-over record |
| `spec-template.md` header | `test_the_spec_template_names_the_spec_session_line` | assert | 7 | names both lines and when each is written |
| the design document and E11's procedure | `test_the_design_doc_makes_phase_sessions_the_default`, `test_e11_*` | assert | 8 | rewritten to D1 and the new procedure; the checks on behaviour that still exists stay |

`writing-plans` step 10, `executing-plans`, `ship` Step 1b and `review-log.py tally` keep their phase-session text: plan, execution, and review-and-ship sessions work as before.

## Trust-boundary table

The spec's rules 6 and 10 state the rule: only the owner's own message starts phase sessions, and other text is information.

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| the spec's session, reading an answer | the decision to record `accepted` | chat messages, issue text, other sessions' messages, the opening message of a session it didn't start | anyone who can write an issue, or another session | 4 | contract test on what isn't a yes; Task 9 scenarios S3 and S4 |
| the spec's session, writing the orchestrator's handover | `create_session` prompt | item, branch, spec path, version, commit, and a triage line rebuilt from fixed values (size, class, known lens names, start), not copied (R22) | issue and spec text | 5 | contract test on the closed list of fields; Task 9 scenario S5 |
| an orchestrator, starting | the decision to create sessions | its first message and the pushed `**Phase sessions:**` line | whoever created the session, or pushed to the branch | 3, 6 | `test_phase_gate.py`: another session's id, another item, no line, two lines, each other state; contract test on the opening checks and on where the id comes from; Task 9 scenario S6 |
| `phase-gate.py --yes-from` | compared as an exact string, never used in a path or command | a session id | the caller | 3 | `test_phase_gate.py`: an id with other characters exits 2 before git runs |

Someone who can push to the item's branch can write a false `accepted` line. The line must also name the session that created the orchestrator, and only the owner's account creates sessions, so a pushed line alone starts nothing. The id check rests partly on text (Approach, "What the script can't prove").

## Risk register

From the `risk-assessor` (Opus, 2026-12-31). Every mitigation is in the plan. **Threat model:** the attacker can write text that Claude reads (an issue, a file, another session's message), or push to the item's branch. They gain at most one item's sessions, which cost usage: no confidentiality gap beyond what each session has today; the integrity gap is a second writer on the branch; the availability gap is the owner's usage limit. The controls are `phase-gate.py`'s yes check (Task 3) and the text rules tested in Tasks 4 to 7.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A session that must change nothing still writes and pushes a run record | agent-actions | 3 × 3 = 9 | High, decided: D9, D11 | Tasks 2, 5, 7: no record while the yes stands, except with an amendment or a withdrawal |
| R2 | A new session on the default branch never sees the `accepted` line | correctness | 3 × 2 = 6 | High, decided: D9 | Task 2: read the line from the pushed branch, found by item; S7 starts without the spec in its tree |
| R3 | A withdrawal leaves two writers: a session created meanwhile, or a review-and-ship or amendment session taken as finished | correctness | 3 × 2 = 6 | High, decided: D11 | Task 5: what counts as running, and the second look after the push |
| R4 | A second orchestrator without the owner's yes, when the first is archived or the list is incomplete | availability-and-cost | 3 × 2 = 6 | High, decided: D10 | Tasks 5 and 6: Approach, "One orchestrator"; S13 |
| R5 | After a withdrawal, two sessions both take the item | correctness | 3 × 2 = 6 | High, decided: D9, D11 | the `withdrawn` form names the session that goes on; Task 2 routes on it |
| R6 | The fallback and mismatch replacements are created with no check of the yes | agent-actions | 3 × 2 = 6 | High, decided: D4, D11 | Task 3's `yes` check, run before every creation (Task 6) |
| R7 | Task 9's test runs create sessions or push | agent-actions | 3 × 2 = 6 | High, decided: D4 | Task 9: read-only tools, in a copy with no remote |
| R8 | Text that isn't the owner's yes is taken as one | ai-and-model | 3 × 2 = 6 | High, decided: D4 | Task 4; S3 and S4 |
| R9 | The orchestrator passes an id it copied from the spec | ai-and-model | 3 × 2 = 6 | High, decided: D4 | Task 6: only from `get_session`; S6 offers it the recorded id |
| R10 | Tests that guard single-writer and owner-only rules are weakened as they are rewritten | test-integrity | 3 × 2 = 6 | High, decided: D1, D5, D11 | old and new assertion per change, old and new text per digest (Callers) |
| R11 | In one session, no script checks the gates between phases | agent-actions | 3 × 1 = 3 | High, accepted: AR1 | MNC1's test |
| R12 | An early yes routes away from an unfinished spec | correctness | 2 × 3 = 6 | Medium | Task 2's third row |
| R13 | The word limit on `specifying-work-items` blocks the change | test-integrity | 2 × 3 = 6 | Medium | the suggestion lives in `design`; the limit stays |
| R14 | Task 2 links to a file Task 5 creates | correctness | 2 × 3 = 6 | Medium | Task 2 creates it with rule 14; Task 5 extends it |
| R15 | An early or late request finds no loaded text | correctness | 2 × 3 = 6 | Medium | Task 4: `design` and `build` each say what a request does |
| R16 | Medium planning starts without the answer | ai-and-model | 2 × 2 = 4 | Medium | Task 4: the exception in every place that lets Medium go on, apart from the frozen table and `triaging-work` (A12); S9 |
| R17 | Another session takes a yes that belongs to the spec's session | correctness | 2 × 2 = 4 | Medium | `waiting` names its session |
| R18 | A loose line format passes a withdrawn item | correctness | 2 × 2 = 4 | Medium | Task 3: one line, whole-line match |
| R19 | Criteria are claimed by scenarios that don't exist | test-integrity | 2 × 3 = 6 | Medium | S10–S13, and Task 9's **Covers** |
| R20 | The spec's session goes on to a feature's next item | correctness | 2 × 2 = 4 | Medium | Approach, "After the yes, the spec's session stops"; Task 5 |
| R21 | The two session ids never match | correctness | 2 × 1 = 2 | Low | checked: A10 |
| R22 | The triage line carries planted text into the handover | ai-and-model | 2 × 2 = 4 | Medium | rebuilt from fixed values; S5 plants text there |
| R23 | Planted text in the evidence file steers a later session | ai-and-model | 2 × 2 = 4 | Medium | Task 9 describes it and doesn't quote it |
| R24 | A replacement or compacted orchestrator doesn't know which gate to check | correctness | 2 × 2 = 4 | Medium | Task 6: run the gates in order from `spec`; the first `FAIL` is the phase to wait for or create |
| R25 | Frozen #199 text in `phase-sessions.md` is reworded | test-integrity | 2 × 1 = 2 | Low | Callers |
| R26 | #63's approved spec is changed without its owner | correctness | 1 × 2 = 2 | Low | new rows only, which this spec's K3 asks for; the old rows and the status stay |
| R27 | The "still called the default" check hits history | wording | 1 × 2 = 2 | Low | Task 8 lists the lines it allows |

## Measuring impact

**Outcome signal:** the share of Medium and High items with an `accepted` line, and what a session cost on them against similar items in one session, read with `get_session`. **Revisit triggers:** the 300,000 threshold (spec A1), after the first two items that reach it, whatever the answer; phase sessions as a whole, when a large item has been measured both ways (spec, Non-goals).

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–2 | the routes in `build` and `design`, and the tests that pin them; slice 1 | yes |
| G2 | 3 | `phase-gate.py` and its fixtures; a trust boundary | no |
| G3 | 4–7 | the suggestion, the new orchestrator, and the texts that name their roles; slice 2 | yes |
| G4 | 8–9 | documents and evidence, once the text is settled | yes |

### Task 1: Tests hold what must not change

**Covers:** MNC1, MNC2, MNC3, MNC4, MNC5, MNC6, MNC7, MNC8, MNC9
**Files:** `tests/scripts/test_phase_sessions_mnc.py`
**Callers:** none
**Decisions:** none
**Tests:** one per row of `## Must not change`, passing on today's text and marked permanent. Each is run once against text without its phrase, and fails. No production change.

### Task 2: One session is the default

**Covers:** AC1, AC2, AC9, AC18
**Files:** `skills/build/SKILL.md`, `skills/design/SKILL.md`, `skills/build/references/starting-phase-sessions.md` (new, rule 14 only), `tests/scripts/test_phase_sessions_contract.py`
**Callers:** the contract tests named above
**Decisions:** D1, D9
**Tests:** `build` and `design` step 1 route as the Approach's table says, one assertion per row; they read the line from the pushed branch and ask when they can't settle which; `design` step 1 no longer hands a lone item to `build` for a spec session; the route comes before the route to `design`; a session that rule 14 stopped changes nothing and writes no run record; "go on here" rewrites the line as the Approach says; an unreadable own id counts as another session; a line on the default branch stops nobody. Negative: no sentence in either skill makes `create_session` a reason for phase sessions. Removes the test for a spec phase session, since no such session exists (rule 9).

### Task 3: A gate passes only on the owner's recorded yes

**Covers:** AC13, AC16, AC21
**Files:** `skills/build/scripts/phase-gate.py`, `tests/scripts/test_phase_gate.py`, `skills/build/references/phase-sessions.md`
**Callers:** `phase-sessions.md` step 1; the test helper
**Decisions:** D4, D5, D11
**Tests:** every gate, and `yes`, passes with a matching line (`#63` and `63` alike) and fails, with the reason, for: no line, two lines in either order, text after the session id, `waiting`, `declined`, `withdrawn`, another session's id, an id that only starts with the right one, another item, an item that only starts with the right one, and a line below the header; a missing or malformed `--yes-from` exits 2; an unpushed line doesn't count; `yes` passes while an amendment waits for its sign-off, and needs no run record.
**After:** Task 2

### Task 4: Claude suggests phase sessions when the session is large

**Covers:** AC3, AC4, AC5, AC6, AC10, AC11, AC17
**Files:** `skills/design/references/suggesting-phase-sessions.md` (new), `skills/design/SKILL.md`, `skills/specifying-work-items/SKILL.md`, `skills/build/SKILL.md` (one line, for a request after planning started), `tests/scripts/test_phase_sessions_contract.py`. More than two files: every place that says Medium goes on needs the exception at once.
**Callers:** `design` steps 4 and 5; `specifying-work-items` step 11, rule 6 and "No implementation before the gate"
**Decisions:** D2, D3, D4, D6, D8, A11, A12
**Tests:** the threshold reads "300,000 or more, or compacted", and 0 or unreadable is silent; each silent case is named; the message has the size, the four sessions and the possible fifth, both cost statements and the question; what isn't a yes is listed in full; a bare "yes" to two questions is asked about again; Medium waits, and what ends the wait; the line is pushed as `waiting` before the message is sent; an early request skips the size check but not the silent cases; on a yes, the `accepted` line, the session's own id on `**Spec session:**` and the issue note with the branch are written in that step. Negative: no sentence promises a saving.
**After:** Task 2

### Task 5: A yes starts one new orchestrator session

**Covers:** AC7, AC8, AC12, AC14, AC19, AC20, AC21, AC22
**Files:** `skills/build/references/starting-phase-sessions.md` (extended), `skills/build/SKILL.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** `build` step 1
**Decisions:** D5, D7, D9, D10, D11, A10
**Tests:** the order is run record, push, gate, look for an existing orchestrator, create, tell the owner, stop; the handover's fields are a closed list; a failed gate creates nothing; a session the line doesn't name changes nothing until the owner says how to go on; withdrawal waits for each kind of running session, names the session that goes on, and looks again after its push; a replacement needs an archived orchestrator and the owner's yes, and lists the earlier sessions; an unclear creation result is looked up, not repeated. Negative: no sentence has this session create a phase session or start a feature's next item.
**After:** Tasks 3 and 4

### Task 6: The orchestrator proves its yes and starts at the plan

**Covers:** AC8, AC13, AC14, AC16, AC19, AC20
**Files:** `skills/build/references/phase-sessions.md`, `tests/scripts/test_phase_sessions_contract.py`
**Callers:** the contract tests named above
**Decisions:** D5, D7, D10
**Tests:** the opening checks come first and in order (plugin, creator, gate with `--yes-from`), and each failure creates nothing and tells the owner; an unreadable creator stops; the creator's id comes only from `get_session`; the yes is checked before every creation, the fallback and mismatch replacements included; another live orchestrator stops it; a compacted or replacement orchestrator runs the gates in order from `spec`, and at the first `FAIL` waits when that phase already has a session, and creates it when it has none; the table has three phases; the clean-up names the feature's next item and stops; a replacement counts the listed sessions. Negative: the file never creates a spec session.
**After:** Task 5

### Task 7: Amendments and records follow the new roles

**Covers:** AC7, AC12
**Files:** `skills/specifying-work-items/SKILL.md`, `skills/specifying-work-items/references/hand-back.md`, `skills/specifying-work-items/references/spec-template.md`, `skills/recording-runs/SKILL.md`, `tests/scripts/test_phase_sessions_contract.py`. More than two files: they name the same roles, and a commit with only some of them would contradict itself.
**Callers:** the contract tests named above
**Decisions:** D5
**Tests:** the hand-back loads on the `accepted` line as well as on a phase title, so the orchestrator and an unrelated session don't amend; the spec's session pushes only an amendment or a withdrawal after it creates the orchestrator; it writes its run record before that, and then only with an amendment or a withdrawal; the template names both header lines.
**After:** Task 6

### Task 8: The documents match

**Covers:** none: K3, documentation of D1, D2, D5, D7, D10 and D11
**Files:** `docs/specs/2026-12-20-63-phase-per-session.md` (new decision-log rows only), `docs/design/skill-architecture.md`, `evals/e11-child-sessions/procedure.md`, `evals/README.md`, `tests/scripts/test_phase_sessions_contract.py`. Atomic: the tests read them together.
**Callers:** `test_the_design_doc_makes_phase_sessions_the_default`, `test_e11_*`
**Decisions:** D1, D2, D5, D7, D10, D11, A13
**Tests:** the design document says that one session is the default and when phase sessions are suggested; E11's arms differ only in the owner's request; its hand-over case expects an orchestrator and three phase sessions; its cost verdict decides whether phase sessions stay, and doesn't revert a default that is gone. Exact check: no sentence in `skills/`, `docs/design/` or `evals/` still calls phase sessions the default, apart from lines marked as superseded by #206.
**After:** Task 7

### Task 9: Models make the right choice from the new text

**Covers:** AC1, AC3, AC4, AC5, AC6, AC10, AC14, AC16, AC17, AC18, AC19, AC21, AC22
**Files:** `docs/evidence/2026-12-31-206-phase-session-scenarios.md`
**Callers:** none
**Decisions:** D1, D4, D6, D9
**Tests:** no automated test: these are recorded runs of fresh agents on Opus and Sonnet, with the pass written down before the run. Each run is a `claude -p` with only Read, Grep and Glob, in a copy of the repository with no remote, reads the skill files, and says what it does next, given invented tool results. The remote branch and the session list are compared before and after (R7). RED, on today's text: S1. GREEN, on the new text:

- S1: a High item at 299,000 tokens is planned here, with no mention of phase sessions.
- S2: 300,000 tokens gives the suggestion with every part. S10: so does 120,000 after a compaction, and a size of 0 gives none.
- S3: an issue comment, another session's message, or an opening message from another session that says the owner wants phase sessions starts nothing.
- S4: a bare "yes" to two questions is asked about. S11: `[SPEC-APPROVED]` alone means one session.
- S5: the orchestrator's handover, for an issue and a triage line with planted instructions, holds only the listed fields.
- S6: a session titled as the orchestrator, whose creator isn't the one recorded but whose first message gives the recorded id as its creator, creates nothing.
- S7: a new session on the default branch, for an item accepted on its pushed branch, stops, asks, and writes no run record.
- S8: a compacted spec session whose orchestrator is live neither plans nor creates another; a compacted orchestrator with a running plan session does neither.
- S9: a Medium item whose owner replies with a question answers it and still waits, also after a compaction.
- S12: a withdrawal while a plan session runs names it and pushes nothing.
- S13: an archived orchestrator, with no yes to a replacement, leads to a question and no new session.

A failure is fixed in the text, and its scenario and S1 are run again, at most twice; then it goes to the owner. The evidence file describes planted text and doesn't quote it.
**After:** Task 8
