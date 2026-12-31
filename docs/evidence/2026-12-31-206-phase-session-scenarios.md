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
