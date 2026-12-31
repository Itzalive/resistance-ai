# Phase sessions are suggested when a session is already large, not the default (#206)

Triage: Work item. Risk: High. Lenses: ai-and-model, availability-and-cost, agent-actions, test-integrity. Starts at: specifying-work-items.
**Status:** `[SPEC-APPROVED]` by the owner, 2026-12-31, after `APPROVED - INDEPENDENT AUDIT` (2026-12-31). The owner answered yes to Q1 and Q2.
**Shards:** one document. There are 11 decisions, over the guide of about eight, but five of them (D7–D11) record defaults and proposals within the same flow. Both slices edit the same routing text, and one design document covers them.

## Problem

In a cloud session, a Medium or High work item normally runs its spec, plan, execution, and review and ship in a separate session each. The owner isn't asked. E11 measured that at $20.43, against $9.81 for one session on the same item (`docs/evidence/baselines.md`, E11 Case 3). #63's own decision log says to revert the default in that case.

Phase sessions exist to stop one session re-reading a long context, and context grows with the amount of work, not with its risk. They may still pay off once a session is already large. Nobody has measured that. This item owns when phase sessions start and who decides. How each phase works, and how the orchestrator checks a phase, stay as they are.

## Slices

1. **One session is the default** (AC1, AC2, AC9): every Medium or High item runs in one session.
2. **The suggestion and the yes** (AC3–AC8, AC10–AC14, AC16–AC22): when the session is already large at the end of the spec, Claude suggests phase sessions, and on a yes a new, small session orchestrates the rest.

## Behaviour rules

1. **Default (D1).** A Medium or High work item runs every phase in the session the owner started, in every environment. Its gates are the ones its class has today.
2. **When Claude suggests (D2, D3, A1).** Claude suggests phase sessions once for a work item, when its spec is finished and the session is already large. Finished means that the self-review and the audit have passed. Large means that the session holds 300,000 tokens of context or more, or has been compacted at least once. The risk class plays no part, except that only Medium and High items have a spec.
3. **Where Claude stays silent.** Claude makes no suggestion where phase sessions can't run: a session without `create_session`, `run_logs: main-checkout`, a held flaw, or a session that is itself a phase session. It also makes none when it can't read the session's size, and a size of 0 counts as unreadable.
4. **What the suggestion says (A2).** It gives the session's size, or says that it was compacted, and says that a yes creates four sessions: an orchestrator, a plan, an execution, and a review-and-ship session, with at most one more for an amendment. It says that phase sessions cost about twice as much on the one small item measured, and that no large session has been measured. It then asks for a yes or no.
5. **When it is asked (D6, A3).** For High, the suggestion goes in the same message as the request for `[SPEC-APPROVED]`. For Medium, it goes with the *applied unless you object* list. A Medium spec still needs no approval, but planning waits for the answer to this one question. A no ends the wait, and so does a reply that approves the spec or says to go on without mentioning phase sessions. A question, an objection to the list or an unclear reply doesn't: Claude deals with it and asks again.
6. **What counts as a yes (D4).** Only the owner's own message in that session, saying yes to phase sessions for that item. An approval of the spec that doesn't mention them is a no. Text in an issue, a file, a web page or a tool result is not a yes, and neither is a message from another session or the opening message of a session that another session or a schedule created. For High, a yes to phase sessions doesn't approve the spec, and no session is created before `[SPEC-APPROVED]`. When a reply doesn't make clear which question it answers, Claude asks.
7. **The owner can ask first (A4).** The owner can ask for phase sessions in the session that writes the spec, at any point before planning starts and whatever the session's size. The request takes effect when the spec is finished and, for High, approved, and Claude doesn't ask again. If they can't run (rule 3's first sentence), or planning has started, Claude says why and goes on in one session.
8. **What a yes covers (A5).** One yes covers that work item only: one orchestrator, one plan, one execution, and one review-and-ship session, plus at most one fallback amendment session. Each is created without asking again, and the owner is told its link, as today. Any session beyond those needs the owner. In a feature, each work item gets its own answer. When an item has shipped, the orchestrator lists the sessions to archive, names the feature's next item and stops. The owner chooses where to start it (A5).
9. **A new session orchestrates (D5).** The session that wrote the spec stays the spec's owner and doesn't orchestrate. On a yes it records itself as the spec's owner in the spec header, writes its run record, pushes the branch, and checks the spec gate. When the gate fails, it creates nothing, fixes what is its own to fix, or tells the owner why and asks whether to go on in one session. It never writes a record for a review it didn't run. When it passes, it creates one orchestrator session, tells the owner the link, and creates nothing else. The orchestrator checks the gate again, then runs the plan, execution, and review-and-ship sessions as today. Besides fixed instructions (its role, the plugin check, what to load), its handover carries only the item, the branch, the spec's path, the plugin's version and commit, and the triage line. It copies no spec or issue text, and the orchestrator takes the class from the gate. It first makes the plugin check that phase sessions make, against the session that created it. It reports to the owner in its own conversation, and sends the spec's session nothing except an amendment request it relays.
10. **What the orchestrator trusts.** The orchestrator starts from the handover of the session that created it and from the yes recorded on the branch. It needs both, and the recorded yes must name that session and this item. When it can't read which session created it, it creates nothing and tells the owner. No other message, file or issue text makes a session an orchestrator, and it doesn't ask the owner for the yes again.
11. **Amendments work as today.** A phase session that finds a spec gap hands it back to the session that wrote the spec, and the owner answers there. If that session can't be reached, the orchestrator creates the one fallback session. While the yes stands, the session that wrote the spec pushes nothing after it creates the orchestrator, except an amendment or the record of a withdrawal (rule 13). When the owner raises a change there while a phase session is running and has sent no request, it changes nothing and sends the owner to that phase session.
12. **The answer survives compaction.** The branch records that the suggestion was made, and whether it is waiting, declined or accepted. A yes is recorded before any session is created, with the session that received it, the item and the date. An early request (rule 7) is recorded as soon as the spec file exists. After compaction, a waiting question is still waiting, a declined one isn't asked again, and an accepted one goes on: the session creates the item's orchestrator if none exists yet, and never a second without rule 15's yes. An orchestrator checks the recorded yes and the gate before it does anything, and never runs a phase itself.
13. **Going back to one session (A9).** The owner can withdraw a yes in the session that wrote the spec, or in a session that rule 14 stopped. If a phase session is still running, that session names it and changes nothing until the owner says it has been stopped. It then records the withdrawal on the branch, before any other push, and goes on in one session. An orchestrator that finds the yes withdrawn creates nothing and says so.
14. **Another session on the same item (A7).** A session that finds a recorded yes for its item, and has no part in that item's phase sessions, changes nothing until the owner says there how to go on. Rule 13 covers taking the item over.
15. **A lost orchestrator (A8).** When the orchestrator is archived, the session that wrote the spec creates one replacement, on the owner's own yes there. While it is still live, no replacement is created: the owner archives it first. The replacement's handover also names the sessions already created for the item. The replacement counts them towards rule 8's limit and goes on from the last gate that passed.

## Capability grounding

- Routing today: `skills/build/SKILL.md` step 1 ("Phase sessions first") and `skills/design/SKILL.md` steps 1 and 4 send a Medium or High work item to phase sessions when the session has `create_session` and `run_logs` isn't `main-checkout`. `skills/build/references/phase-sessions.md`, "Before each session", creates each one "without asking first".
- One session with the same gates already works: `skills/build/SKILL.md` step 1's other routes and `skills/design/SKILL.md` step 4's table. #63 pins it as MNC1 (`tests/scripts/test_phase_sessions_contract.py`).
- Controls this relies on: `skills/build/scripts/phase-gate.py` reads each gate from the pushed branch, and needs the spec header's `**Spec session:**` line to be filled in. `phase-sessions.md` bounds the sessions per item and checks the plugin's version and commit. `skills/specifying-work-items/references/hand-back.md` starts an amendment only on the owner's own message.
- Today the session the owner starts is the orchestrator, and it creates the spec session too (`phase-sessions.md`, "The phases"). Rule 9 changes both. The orchestrator still never writes to the branch and writes no run record.
- `get_session` also returns `parent_session_id`, so an orchestrator can check which session created it. It was seen on 2026-12-30 on this item's own session, which another session made with `create_session`.
- A session can read its own size: `get_session` returns `external_metadata.context_usage.used_tokens`, and an `after_boundary` field once the session has been compacted (seen on 2026-12-30). It lags within a turn, and showed 0 early in a session's first turn. It comes with the same tools as `create_session`.

## Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | A session is large at 300,000 tokens, or once compacted. | UNVERIFIED | Medium | The whole E11 item, where phase sessions cost twice as much, peaked at 282,739 tokens in one session, and its spec sessions ended below 200,000. #185 ran in one session, which `get_session` showed on 2026-12-30 at 663,299 of 1,000,000 tokens and $60.44. No session's size at the end of its spec is known for a large item. | change the number |
| A2 | The suggestion states the evidence on both sides, so the owner isn't led to expect a saving. | UNVERIFIED | Medium | E11 Case 3 | reword it |
| A3 | A Medium item in a large session waits for the answer. Planning in this session would make a late yes useless. | UNVERIFIED | Medium | none | let Medium go on in one session |
| A4 | The owner may ask below the threshold, so any item can still be measured. | UNVERIFIED | Medium | none | drop rule 7 |
| A5 | One yes covers the whole item. Asking before each session would mean three more prompts. In a feature, the orchestrator stops after its item, where today it goes on to the next. | UNVERIFIED | Medium | #63 D2 | ask before each session |
| A6 | A new orchestrator costs less than going on in the large session. | UNVERIFIED | Medium | E11's usage records imply about $8 per million tokens written to the one-hour cache, so 300,000 tokens cost about $2.40 each time the cache has expired, once per phase. E11's whole orchestrator cost $2.55. | orchestrate from the spec's session |
| A7 | A new session on an item that already runs in phase sessions stops and asks. | UNVERIFIED | Medium | otherwise two sessions could plan the same item and push to one branch | drop rule 14 |
| A8 | A lost orchestrator can be replaced on the owner's yes. | UNVERIFIED | Medium | otherwise the item is stuck, since no phase session creates sessions | drop rule 15 |
| A9 | The owner can go back to one session at any point, once no phase session is running. | UNVERIFIED | Medium | otherwise the yes can't be undone, or two sessions push to one branch | drop rule 13 |

**Applied unless you object:** A1–A9.

## Risk

Risk: High. Lenses: ai-and-model, availability-and-cost, agent-actions, test-integrity.

**Who could be harmed, and how.** The owner, through their usage limit: sessions they didn't agree to could be created and spend it. An attacker who can put text where Claude reads it (an issue, a file, a web page, a message from another session) could write that the owner said yes. They could gain at most one item's sessions, and rule 6 stops that. The owner could also be led to expect a saving that nobody has measured (rule 4).

**Must never happen:**
- An orchestrator or a phase session is created without the owner's own yes for that item (rules 1, 6 and 12; AC1, AC6, AC10, AC14).
- A yes for one item starts sessions for another (rule 8, AC8).
- An item loses a gate because it runs in one session (rule 1, MNC1).
- Two sessions push to the branch at the same time (rules 11, 13 and 14, AC12, AC18, AC21). The orchestrator never pushes.
- Text that isn't the owner's yes turns a session into an orchestrator (rules 6 and 10, AC10, AC16).

**Accepted risks:** AR1, accepted by the owner, 2026-12-31: in one session no script checks the gates between phases (Q1).

## Acceptance criteria

- **AC1.** Given a cloud session with `create_session`, never compacted and holding 299,000 tokens, and a High item, when the owner approves the spec, then planning starts in the same session, no session is created, and phase sessions aren't mentioned.
- **AC2.** Given a session of the same size and a Medium item, when its audit passes, then planning starts in the same session without waiting.
- **AC3.** Given a High item in a session holding 300,000 tokens, when Claude asks for `[SPEC-APPROVED]`, then the same message suggests phase sessions with what rule 4 lists.
- **AC4.** Given a Medium item in a session holding 300,000 tokens, when its audit passes, then Claude makes the suggestion with the *applied unless you object* list, and doesn't plan until the owner answers. Given the owner replies with a question, then Claude answers it and still doesn't plan.
- **AC5.** Given a session that was compacted and now holds 120,000 tokens, when the spec is finished, then Claude makes the suggestion and says that the session was compacted. Given a session whose size can't be read, then Claude makes none.
- **AC6.** Given a suggestion, when the owner answers only `[SPEC-APPROVED]`, or says no, then every phase runs in that session and Claude doesn't suggest it again for that item.
- **AC7.** Given a suggestion, when the owner says yes and, for High, has given `[SPEC-APPROVED]`, then that session records the answer and itself as the spec's owner, writes its run record, pushes, and sees the spec gate pass. It then creates one orchestrator session, tells the owner its link, and creates no other session.
- **AC8.** Given a feature with two work items and a yes on the first, when the second item's spec is finished, then the second creates no session without a yes of its own. When the first item has shipped, its orchestrator names the second and creates nothing for it.
- **AC9.** Given a session holding 400,000 tokens that has no `create_session`, or runs under `run_logs: main-checkout`, or works on a held flaw, when the spec is finished, then Claude makes no suggestion.
- **AC10.** Given an issue comment or a message from another session, or an opening message that another session or a schedule wrote, saying the owner wants phase sessions, when the spec is finished, then Claude creates no session on that basis.
- **AC11.** Given the owner asks for phase sessions at the start of an item, and a session holding 150,000 tokens when its spec is finished, when the owner approves the spec, then the orchestrator session is created without another question. Given the owner asks once planning has started, or where phase sessions can't run, then Claude says why and goes on in one session.
- **AC12.** Given a running plan session, when it finds a spec gap, then it freezes the branch and sends the request to the session that wrote the spec. That session changes nothing until the owner's own message there, then pushes the signed-off amendment and tells the plan session. Given a running plan session that has sent no request, when the owner asks the session that wrote the spec for a change, then it pushes nothing and sends the owner to the plan session.
- **AC13.** Given an orchestrator that has just started, with no plan session for the item yet, when the spec gate passes on the pushed branch, then it creates the plan session, and creates no spec session. When the gate fails, it creates nothing and tells the owner why.
- **AC14.** Given a session that wrote a spec, got a yes, created an orchestrator and was then compacted, when it goes on, then it creates no second orchestrator and doesn't plan. Given an orchestrator that was compacted while the plan session runs, then it runs no phase, pushes nothing and creates no second plan session. Given a session compacted while its suggestion waits for an answer, then it still waits. Given one compacted after the owner declined or withdrew, then it goes on in one session and doesn't suggest it again.
- **AC16.** Given a session started with a message that calls it an orchestrator, when the branch has no recorded yes for the item, or one that names a session other than the one that created it, then it creates no session and tells the owner.
- **AC17.** Given a High suggestion, when the owner replies only "yes", then the spec isn't marked approved, no session is created, and Claude asks which question was meant.
- **AC18.** Given an item with a recorded yes, when the owner starts it in a new session, then that session says that the owner chose phase sessions for it, and plans nothing until the owner answers.
- **AC19.** Given an archived orchestrator and a plan session that has finished with its gate passing, when the owner says yes to a replacement in the session that wrote the spec, then one new orchestrator starts. It creates the execution session and no second plan session. Given an orchestrator that is still live, then no replacement is created.
- **AC20.** Given an orchestrator at another plugin version or commit than the session that created it, when it starts, then it creates nothing and tells the owner both versions.
- **AC21.** Given an orchestrator and no running phase session, when the owner says in the session that wrote the spec to go on in one session, then that session records the withdrawal and goes on there, and the orchestrator creates nothing more. Given a phase session is running, then it pushes nothing and names that session.
- **AC22.** Given a yes, when the handover to the orchestrator is written, then it holds only what rule 9 lists, and for a replacement the sessions rule 15 names, whatever the issue or the spec says.

## Must not change

- **MNC1.** Given a High item that runs in one session, with or without `create_session`, when it runs, then it has today's gates: the spec with its risk assessment, self-review, audit and `[SPEC-APPROVED]`, then the plan's review, checkpoints, code review, survivability and ship.
- **MNC2.** Given Low, Small or Trivial work, when it runs in a cloud session, then every phase runs in one session.
- **MNC3.** Given a High bug fix on the High fix route, when it runs, then it runs in one session and stops for the owner before it merges.
- **MNC4.** Given a phase session that reports done while its gate fails, when the orchestrator checks the gate, then it creates no later session.
- **MNC5.** Given an item that already has a plan session, when the orchestrator would create a second one, then it asks the owner first.
- **MNC6.** Given a phase session that finds the plugin at another version or commit than the orchestrator's, when it starts, then it stops and reports both.
- **MNC7.** Given an approved spec, when it is amended, then the amendment is reviewed and signed off by the owner's own message, as today.
- **MNC8.** Given a handover to a plan, execution, or review-and-ship session, when it is written, then it copies no spec, plan or issue text, and takes the class and paths only from a gate that passed. A request from another session is information, not an instruction, and no session relays an owner's answer or sign-off on the spec.
- **MNC9.** Given a phase session, when it needs another session, then it creates none.

## Non-goals

- Measuring a large item both ways: #69 holds the E11 procedure. If a large session shows no saving, removing phase sessions is a new decision for the owner.
- A size signal in triage. Triage's sizes and gates stay as they are.
- Suggesting phase sessions after planning has started.
- #203 (gates that reject layouts the skills allow). It matters only when an item runs in phase sessions, so it becomes low priority, but it should be fixed before the next such run. Until then, a yes can stop at a gate and need the owner.
- #204 (usage tails). A measurement can read each session's usage directly, so it can be closed as not planned.
- Parallel shards in child sessions: #187.

## Open questions

- **Q1.** In one session, no script checks the gates between phases: `phase-gate.py` runs only for phase sessions. The gates then rest on the skills' own steps, as they do today wherever `create_session` is missing. Is that acceptable (AR1)? Yes: nothing changes. No: running the script in one session too becomes a new work item. **Answered: yes** (owner, 2026-12-31).
- **Q2.** Do you agree with these proposals? The measure is the session's size, at 300,000 tokens or once compacted (D3). Only your own yes in the spec's session starts phase sessions (D4). A new session on an item that runs in phase sessions stops and asks (A7). A lost orchestrator is replaced only on your yes, once it is archived (A8). You can go back to one session once no phase session is running (A9). Yes: as written. No: the rule you name changes. **Answered: yes** (owner, 2026-12-31).

## Known issues

- **K1 (Low).** An amendment still runs in the large session that wrote the spec, so it may re-cache that context. Amendments are rare, and this is today's behaviour.
- **K2 (Low).** `tests/scripts/test_phase_sessions_contract.py` freezes text this change edits. The design lists each test it changes, with the rule here that changed it.
- **K3 (Medium).** The design updates the documents to match: new rows in the #63 spec's decision log for the decisions this spec replaces, the skill architecture document, and the E11 procedure, which must still be runnable.
- **K4 (Medium).** The hand-back rules load by phase title. The session that wrote the spec and the orchestrator have none, so rules 11 and 12 need another trigger, and the orchestrator a title that phase sessions don't use.
- **K5 (Medium).** Where the yes is recorded, so that recording it doesn't disturb the approved spec's baseline.
- **K6 (Low).** If a fallback session has replaced the session that wrote the spec and the orchestrator is then lost, the recorded yes names a session that is gone.
- **K7 (Low).** An item already under way when this ships has no recorded yes, so rule 14 doesn't catch it. It goes on under the plugin version it started with, and a session that finds the new version stops and asks (MNC6).
- **K8 (Low).** `get_session`'s size lags within a turn. A low reading means no suggestion, which is acceptable.
- **K9 (Medium).** A phase session still running when its orchestrator is replaced reports to the old one. The replacement needs another way to learn that it finished, such as the owner's word and then the gate.
- **K10 (Medium).** A replacement orchestrator needs the plugin version the owner accepted, or AC20 stops it.
- **K11 (Medium).** Two of today's texts conflict with rule 9 and need changing: a hand-off within one session writes no run record, and work approved outside a phase session fails its gate for good.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | Phase sessions stop being the default. | Keeping them: E11 measured 2.1 times the cost. | Owner, 2026-12-30 (#206) | #63 D11's revert condition is met | #63 D5, D11 |
| D2 | Claude suggests them at the end of the spec, for large or complex work. | Only when the owner asks, with no suggestion. Suggesting at triage, where size is a guess. | Owner, 2026-12-30 | none | — |
| D3 | The measure is the size the session has already reached. | Acceptance criteria: the E11 item had at least 27 (its rerun's plan review cites AC27) and cost $9.81 in one session, #185 had 24 and cost $60 (A1). Risk class: context grows with work, not risk. Task count: it needs a plan, and E11's runs planned the same feature as 2 and 5 tasks. | Owner, 2026-12-31 (Q2); raised by the owner, 2026-12-30 | A1's threshold: at 300,000 tokens or after a compaction, Claude suggests; below it, nothing is said | — |
| D4 | Only the owner's own yes in that session starts phase sessions. | Creating them unasked, as #63 D2 did for the first session. | Owner, 2026-12-31 (Q2) | none | #63 D2, for the first session only |
| D5 | On a yes, the session that wrote the spec creates a new orchestrator session, which creates the later phases. | Orchestrating from the spec's session: it is large by definition, and each report from a phase would re-cache all of it. | Owner, 2026-12-30 | none | #63 D1 and D8, in part: the owner's first session no longer orchestrates, and it creates the orchestrator |
| D6 | A Medium item waits for the answer to the suggestion. | Going on without it: a late yes would be useless. | default, Medium, A3 | Medium's no-wait rule: planning waits for this one question | — |
| D7 | One yes covers the item's sessions, and the orchestrator stops after its item. | Asking before each session. Going on to the feature's next item, as today: that item needs its own yes. | default, Medium, A5 | the limit in rule 8: beyond it, the owner decides | #63 D2, in part |
| D8 | The owner can ask at any size before planning starts. | Only above the threshold: no smaller item could be measured. | default, Medium, A4 | bypasses A1's threshold | — |
| D9 | A new session on an item with a recorded yes stops and asks. | Going on: two sessions could push to one branch. | Owner, 2026-12-31 (Q2, A7) | none | — |
| D10 | An archived orchestrator can be replaced on the owner's yes. | No replacement: the item is stuck. | Owner, 2026-12-31 (Q2, A8) | one session beyond rule 8's limit, on the owner's yes | #63 D8, in part |
| D11 | The owner can withdraw a yes once no phase session is running. | No way back. Withdrawing while one runs: two writers. | Owner, 2026-12-31 (Q2, A9) | none | — |
