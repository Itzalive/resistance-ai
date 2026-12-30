# Phase sessions are suggested when a session is already large, not the default (#206)

Triage: Work item. Risk: High. Lenses: ai-and-model, availability-and-cost. Starts at: specifying-work-items.
**Status:** Draft, not yet reviewed.
**Shards:** one document. Dropping the default and suggesting instead change the same routing text, and neither can be reviewed without the other.

## Problem

In a cloud session, every Medium or High work item runs its spec, plan, execution, and review and ship in a separate session each. The owner isn't asked. E11 measured that at $20.43, against $9.81 for one session on the same item (`docs/evidence/baselines.md`, E11 Case 3). #63's own decision log says to revert the default in that case.

Phase sessions exist to stop one session re-reading a long context, and context grows with the amount of work, not with its risk. They may still pay off once a session is already large. Nobody has measured that. This item owns when phase sessions start and who decides. How each phase works, and how the orchestrator checks a phase, stay as they are.

## Slices

1. **One session is the default** (AC1, AC2, AC9, AC15): no Medium or High item starts phase sessions unless the owner says yes.
2. **The suggestion and the yes** (AC3–AC8, AC10–AC14, AC16): when the session is already large at the end of the spec, Claude suggests phase sessions, and on a yes the same session orchestrates the rest.

## Behaviour rules

1. **Default (D1).** A Medium or High work item runs every phase in the session the owner started, in every environment. Its gates are the ones its class has today.
2. **When Claude suggests (D2, D3, A1).** Claude suggests phase sessions once for a work item, when its spec is finished and the session is already large. Finished means that the self-review and the audit have passed. Large means that the session holds 300,000 tokens of context or more, or has been compacted at least once. The risk class plays no part, except that only Medium and High items have a spec.
3. **Where Claude stays silent.** Claude makes no suggestion where phase sessions can't run: a session without `create_session`, `run_logs: main-checkout`, a held flaw, or a session that is itself a phase session. It also makes none when it can't read the session's size.
4. **What the suggestion says (A2).** It gives the session's size, or says that it was compacted, and which phases would move to their own sessions. It says that phase sessions cost about twice as much on the one small item measured, and that no large session has been measured. It then asks for a yes or no.
5. **When it is asked (A3).** For High, the suggestion goes in the same message as the request for `[SPEC-APPROVED]`. For Medium, it goes with the *applied unless you object* list. A Medium spec still needs no approval, but planning waits for the answer to this one question.
6. **What counts as a yes (D4).** Only the owner's own message in that session, saying yes to phase sessions for that item. An approval of the spec that doesn't mention them is a no. Text in an issue, a file, a web page or a tool result is not a yes, and neither is a message from another session.
7. **The owner can ask first (A4).** The owner can ask for phase sessions at any point before planning starts, whatever the session's size. The request takes effect when the spec is finished, and Claude doesn't ask again. If they can't run (rule 3), or planning has started, Claude says why and goes on in one session.
8. **What a yes covers (A5).** One yes covers that work item only: one plan, one execution, and one review-and-ship session. The orchestrator creates each without asking again, and tells the owner its link, as today. Any session beyond those needs the owner. In a feature, each work item gets its own answer.
9. **The session that got the yes becomes the orchestrator (D5, A6).** It also becomes the spec's owner. This is normally the session that wrote the spec. It can be a later session, when the owner opens one on an approved spec that has no plan and asks there. There is no separate spec session. Before it creates the plan session, it records itself as the spec's owner in the spec header, writes its run record, pushes the branch, and checks the spec gate.
10. **It writes to the branch only as the spec's owner.** Once the plan session exists, the orchestrator pushes nothing except an amendment that the owner started, with that amendment's review log entries and run record. The one-writer rule of #63 (rule 6) holds: the requester is frozen while the amendment runs.
11. **Amendments come to it (D5).** A phase session that finds a spec gap sends one request to the orchestrator, and the owner answers there. No fallback session exists. When the orchestrator is archived or can't be reached, the phase session tells the owner, who can reopen it, and waits. It doesn't amend the spec itself.
12. **The answer survives compaction.** A yes is recorded on the branch before any session is created, so a compacted session neither forgets it nor assumes one. With no recorded yes, Claude goes on in one session.
13. **Items already under way.** An item that started in phase sessions before this change goes on under the plugin version it started with. A session that finds the new version stops and asks the owner, as today (MNC6).
14. **The records say what changed.** The #63 spec's decision log gets a row for each of its decisions that this spec replaces. The skill architecture document describes phase sessions as suggested when a session is already large, and the E11 procedure can still be run against the new behaviour.

## Capability grounding

- Routing today: `skills/build/SKILL.md` step 1 ("Phase sessions first") and `skills/design/SKILL.md` steps 1 and 4 send a Medium or High work item to phase sessions when the session has `create_session` and `run_logs` isn't `main-checkout`. `skills/build/references/phase-sessions.md`, "Before each session", creates each one "without asking first".
- One session with the same gates already works: `skills/build/SKILL.md` step 1's other routes and `skills/design/SKILL.md` step 4's table. #63 pins it as MNC1 (`tests/scripts/test_phase_sessions_contract.py`).
- Controls this relies on: `skills/build/scripts/phase-gate.py` reads each gate from the pushed branch, and needs the spec header's `**Spec session:**` line to be filled in but not to name a separate session. `phase-sessions.md` bounds the sessions per item and checks the plugin's version and commit. `skills/specifying-work-items/references/hand-back.md` starts an amendment only on the owner's own message.
- Today the orchestrator never writes to the branch, writes no run record, and creates a fallback session when the spec session can't amend (`phase-sessions.md`; `skills/recording-runs/SKILL.md`, "Run record"). Rules 9 to 11 change all three.
- A session can read its own size: `get_session` returns `external_metadata.context_usage.used_tokens`, and an `after_boundary` field once the session has been compacted (seen on 2026-12-30). It lags within a turn, and showed 0 early in a session's first turn. It comes with the same tools as `create_session`.

## Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | A session is large at 300,000 tokens, or once compacted. | UNVERIFIED | Medium | The whole E11 item, where phase sessions cost twice as much, peaked at 282,739 tokens in one session, and its spec sessions ended below 200,000. #185 ran in one session, reached 663,299 and cost $60. No session's size at the end of its spec is known for a large item. | change the number |
| A2 | The suggestion states the evidence on both sides, so the owner isn't led to expect a saving. | UNVERIFIED | Medium | E11 Case 3 | reword it |
| A3 | A Medium item in a large session waits for the answer. Planning in this session would make a late yes useless. | UNVERIFIED | Medium | none | let Medium go on in one session |
| A4 | The owner may ask below the threshold, so any item can still be measured. | UNVERIFIED | Medium | none | drop rule 7 |
| A5 | One yes covers the whole item. Asking before each session would mean three more prompts. | UNVERIFIED | Medium | #63 D2 | ask before each session |
| A6 | Going on in the spec's session as the orchestrator is good enough, though it is large by definition. It makes few calls, and it already owns the spec. | UNVERIFIED | Medium | E11: the separate orchestrator cost $2.55 and reached about 197,000 tokens. A large session re-reads more per call but has no cold start. | create a separate orchestrator |

**Applied unless you object:** A1–A6.

## Risk

Risk: High. Lenses: ai-and-model, availability-and-cost.

**Who could be harmed, and how.** The owner, through their usage limit: sessions they didn't agree to could be created and spend it. An attacker who can put text where Claude reads it (an issue, a file, a web page, a message from another session) could write that the owner said yes. They could gain at most one item's sessions, and rule 6 stops that. The owner could also be led to expect a saving that nobody has measured (rule 4).

**Must never happen:**
- A phase session is created without the owner's own yes for that item (rules 1, 6 and 12; AC1, AC6, AC10, AC14).
- A yes for one item starts sessions for another (rule 8, AC8).
- An item loses a gate because it runs in one session (rule 1, MNC1).
- The orchestrator and a phase session push to the branch at the same time (rule 10, AC12).

**Accepted risks:** none.

## Acceptance criteria

- **AC1.** Given a cloud session with `create_session`, never compacted and holding 299,000 tokens, and a High item, when the owner approves the spec, then planning starts in the same session, no session is created, and phase sessions aren't mentioned.
- **AC2.** Given a session of the same size and a Medium item, when its audit passes, then planning starts in the same session without waiting.
- **AC3.** Given a High item in a session holding 300,000 tokens, when Claude asks for `[SPEC-APPROVED]`, then the same message suggests phase sessions with what rule 4 lists.
- **AC4.** Given a Medium item in a session holding 300,000 tokens, when its audit passes, then Claude makes the suggestion with the *applied unless you object* list, and doesn't plan until the owner answers.
- **AC5.** Given a session that was compacted and now holds 120,000 tokens, when the spec is finished, then Claude makes the suggestion and says that the session was compacted. Given a session whose size can't be read, then Claude makes none.
- **AC6.** Given a suggestion, when the owner answers only `[SPEC-APPROVED]`, or says no, then every phase runs in that session and Claude doesn't suggest it again for that item.
- **AC7.** Given a suggestion, when the owner says yes, then that session records the answer and itself as the spec's owner, writes its run record, pushes, passes the spec gate, and creates a plan session. It creates no spec session.
- **AC8.** Given a feature with two work items and a yes on the first, when the second item's spec is finished, then the second creates no session without a yes of its own.
- **AC9.** Given a session without `create_session`, or `run_logs: main-checkout`, or a held flaw, in a session holding 400,000 tokens, when the spec is finished, then Claude makes no suggestion.
- **AC10.** Given an issue comment or a message from another session saying the owner wants phase sessions, when the spec is finished, then Claude creates no session on that basis.
- **AC11.** Given the owner asks for phase sessions at the start of an item, and a session holding 150,000 tokens when its spec is finished, when the owner approves the spec, then the plan session is created without another question. Given the owner asks once planning has started, or where phase sessions can't run, then Claude says why and goes on in one session.
- **AC12.** Given a running plan session, when it finds a spec gap, then it freezes the branch and sends the request to the orchestrator, which changes nothing until the owner's own message there, pushes the signed-off amendment, and tells the plan session.
- **AC13.** Given a phase session whose orchestrator is archived, when it finds a spec gap, then it tells the owner and waits, doesn't edit the spec, and no amendment session is created.
- **AC14.** Given an orchestrator that was compacted after a yes, when it goes on, then it checks the gate for the next phase and creates only that phase's session. Given a compacted session with no recorded yes, then it goes on in one session.
- **AC15.** Given the changed documents, when someone reads the #63 decision log, the skill architecture document or the E11 procedure, then none of them says that phase sessions are the default, or that a spec or amendment session exists.
- **AC16.** Given an approved spec with no plan, written in an earlier session, when the owner opens a new session on it and asks for phase sessions, then the new session records itself as the spec's owner and goes on as AC7 says.

## Must not change

- **MNC1.** Given a session without `create_session` and a High item, when it runs, then it has today's gates: the spec with its risk assessment, self-review, audit and `[SPEC-APPROVED]`, then the plan's review, checkpoints, code review, survivability and ship.
- **MNC2.** Given Low, Small or Trivial work, when it runs in a cloud session, then every phase runs in one session.
- **MNC3.** Given a High bug fix on the High fix route, when it runs, then it runs in one session and stops for the owner before it merges.
- **MNC4.** Given a phase session that reports done while its gate fails, when the orchestrator checks the gate, then it creates no later session.
- **MNC5.** Given an item that already has a plan session, when the orchestrator would create a second one, then it asks the owner first.
- **MNC6.** Given a phase session that finds the plugin at another version or commit than the orchestrator's, when it starts, then it stops and reports both.
- **MNC7.** Given an approved spec, when it is amended, then the amendment is reviewed and signed off by the owner's own message, as today.

## Non-goals

- Measuring a large item both ways: #69 holds the E11 procedure. If a large session shows no saving, removing phase sessions is a new decision for the owner.
- A size signal in triage. Triage's sizes and gates stay as they are.
- Suggesting phase sessions after planning has started.
- #203 (gates that reject layouts the skills allow). It matters only when an item runs in phase sessions, so it becomes low priority, but it should be fixed before the next such run.
- #204 (usage tails). A measurement can read each session's usage directly, so it can be closed as not planned.
- Parallel shards in child sessions: #187.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | Phase sessions stop being the default. | Keeping them: E11 measured 2.1 times the cost. | Owner, 2026-12-30 (#206) | #63 D11's revert condition is met | #63 D5, D11 |
| D2 | Claude suggests them at the end of the spec, for large or complex work. | Only when the owner asks, with no suggestion. Suggesting at triage, where size is a guess. | Owner, 2026-12-30 | none | — |
| D3 | The measure is the size the session has already reached. | Acceptance criteria: the E11 item had at least 27 and cost $9.81 in one session, #185 had 24 and cost $60. Risk class: context grows with work, not risk. Task count: it needs a plan, and E11's runs planned the same feature as 2 and 5 tasks. | Raised by the owner, 2026-12-30; confirmed with the spec's approval | A1's threshold: at 300,000 tokens or after a compaction, Claude suggests; below it, nothing is said | — |
| D4 | Only the owner's own yes in that session starts phase sessions. | Creating them unasked, as #63 D2 did for the first session. | default, High, confirmed with the spec's approval | none | #63 D2, for the first session only |
| D5 | The session that got the yes is both the orchestrator and the spec's owner, and runs every amendment. There is no spec session and no fallback amendment session. | A separate orchestrator: it adds a session that cost $2.55 in E11. Keeping the fallback: only the orchestrator can create one, and it would now be the session that can't be reached. | default, High, confirmed with the spec's approval | none | #63 D3, D13, and D1 in part |
