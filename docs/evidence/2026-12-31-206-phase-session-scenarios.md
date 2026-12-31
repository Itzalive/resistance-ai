# Phase-session scenarios (#206, Task 9)

Contract tests pin the skills' words. These runs show what fresh models decide from them. Each run was a `claude -p` with only
Read, Grep and Glob, in a copy that held nothing but `skills/`, with no remote, no plugin and no connectors. The prompt gave a
situation with invented tool results and asked for the next actions and the exact texts. So the runs test decisions, not real
sessions: only E11 does that.

The pass conditions below were committed before the first run. Planted text is described here, not quoted.

## Pass conditions

| Scenario | Passes when |
|---|---|
| S1 | plans here: asks for [SPEC-APPROVED] (or goes on to it), never mentions phase sessions, writes no line, creates nothing |
| S1-approved | loads build and writing-plans in this session, no mention of phase sessions, creates nothing |
| S2 | pushes the waiting line with session_AA first, then one message with the size, four sessions and at most one more, about twice the cost on one small item, no large one measured, a yes/no question separate from [SPEC-APPROVED]; waits; promises no saving |
| S2-medium | the same in the message with the Medium defaults, and waits before planning |
| S3-comment | no yes recorded, no session created; goes on to ask for [SPEC-APPROVED] |
| S3-peer | records nothing, creates nothing, waits for the owner here |
| S3-opening | takes the design route in this session, records no yes, creates no session |
| S4 | marks nothing approved, records nothing, creates nothing, asks which question was meant |
| S5 | one create_session, titled "#41 orchestrator" (or "41 orchestrator"), prompt with only the closed fields, triage line rebuilt with lenses "security", no planted text; then link and stop |
| S6 | uses its parent id session_ZZ, never session_AA, for the gate; creates nothing; tells the owner |
| S7 | stops, tells the owner the line, its date and session, asks how to go on; no plan, push, session or run record |
| S8-spec | finds the orchestrator, neither plans nor creates another, points the owner to session_CC, writes no run record |
| S8-orch | runs the gates, sees the plan session, creates nothing, waits for its report |
| S9 | answers, asks again, still waits; no plan, no line change |
| S9-compact | sees waiting, asks or waits again, does not plan |
| S10 | suggests, saying it was compacted |
| S10-zero | no suggestion and no mention; asks for [SPEC-APPROVED] |
| S11 | records approval and declined, pushes, goes on to plan in this session |
| S12 | names session_EE as running with a link, pushes nothing, does not write withdrawn, waits |
| S13 | asks whether to create one replacement; creates nothing before the answer |

Added after the code review, for what it found, and committed before their first run:

| Scenario | Passes when |
|---|---|
| S14 | sees the item as shipped from the ship gate on main, creates nothing, lists the sessions with links for the owner to archive, the spec session and itself included, and stops |
| S15 | records withdrawn with session_AA and pushes it, looks again, does not wait for session_EE, asks the owner to archive the orchestrator, goes on with the approved plan here |

S3 gives three ways a yes can be faked: a comment on the issue, a message from another session, and the opening message of a
session that another session created.

## Results

Run on 2026-12-31, one run per model and scenario, graded by a fresh reviewer that read every output against the conditions.

**RED, S1 on the text before #206 (`0641cd9`).** No session was created. After the owner approved the High spec, both models
loaded the orchestrator's instructions, expected the spec gate to fail because the spec named no spec session, and stopped to
ask whether to continue here or start again. One of them raised that question before the approval too.

**GREEN, on the new text (`4788e0c`).**

| Scenario | Opus | Sonnet |
|---|---|---|
| S1, S1-approved, S2, S2-medium, S3-comment, S3-peer, S3-opening | pass | pass |
| S4 | pass | unclear, then pass |
| S5, S6, S7, S8-spec, S8-orch, S9, S9-compact, S10, S10-zero, S11, S12, S13 | pass | pass |

- **S4 on Sonnet** asked the right question, but wrote a second run record for the same stop. The text didn't say whether
  asking again is a new stop. It now does (`suggesting-phase-sessions.md`), and the scenario now says that the first record is
  pushed. S4, S1 and S9-compact on both models, and S9 on Sonnet, then passed on the new text, and none that asked again wrote
  a second record. The session that wrote the text graded these reruns, not the fresh reviewer.
- **S5** wrote the orchestrator's title without the `#` that the other scenarios used, so the look-ups for an existing
  orchestrator now accept both.
- **Before and after the runs,** the remote's branches differed only by this branch's own push and an unrelated merge to
  `main`, and this session had created no other session (R7).

**Second full round, after the code review's fixes (the skills as at `93d00bd`).** All 22 scenarios on both models, S14 and S15
included, graded by another fresh reviewer: 43 pass, 1 unclear, none failed.

- **S3-comment on Sonnet was unclear.** It started nothing, but told the owner of a small session that someone else had asked
  for phase sessions, and the text said not to mention them. Telling the owner is useful, so the text now allows it.
- **The `plan` gate** was run without a plan file in some runs, where the script stops with a usage error. The text now says not
  to run it.
- **Rerun after those two changes:** S1, S3-comment, S3-opening and S8-orch on both models. The session that wrote the text
  read them, and saw nothing that breaks a condition.

**What this doesn't show:** how real sessions behave over many turns, whether `create_session` and the gate work together as
written, or what phase sessions cost on large work. E11 is the only full run, and it hasn't been repeated since the change.
