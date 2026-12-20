# A fresh session per phase, with amendments handed back to the spec session (#63, part of #47 step 10)

Triage: Work item. Risk: High. Lenses: ai-and-model, availability-and-cost. Starts at: specifying-work-items.
**Status:** Draft. Q1–Q3 answered by the owner (D1–D3). Risk-assessor answers applied; Q4–Q8 open for the owner. Waiting for review and `[SPEC-APPROVED]`.
**Shards:** one document. The hand-back rule is part of the handover contract (the handover prompt names the session that owns the spec), so neither can be reviewed or reverted alone. The E11 measurement is a slice of this spec; its usage fields follow #185 once that settles.

## Problem

A Medium or High work item runs every phase in one session today: spec, risk assessment, audits, plan, execution, code review, survivability and ship. In a cloud session that context sits at 150k–370k tokens, and every tool call re-reads it. forrest-assistant #107 S2 did exactly this. It reached 265M cache-read tokens and $109 in about 24 hours: 97% of its tokens were cache reads, about 240 read per output token. Waiting on owner answers let the cache expire, and compactions rewrote it, which added 5.8M of cache writes (#63, 2026-12-20 comment).

Loop-backs make it worse. When a later phase finds a gap that needs a spec amendment, nothing says which session runs it, so the long build context does. On #132 the plan session ran the amendment itself, which took four hours and three rejected audits, while the spec session sat idle (#63, 2026-12-12 comment).

Phase state already lives in files: the triage line, approval tags, plan, review log, tracker and branch. A fresh session can start from them the way a session resumes after compaction (A1). This item owns where each phase runs and how an amendment gets back to the spec's owner. How each phase works stays as it is.

## Slices

1. **Phase sessions from a hub** (AC1–AC4, AC7, AC10, AC12): the hub, phase sessions, handover contract and plugin check, and the fallback to one session where the work is too small or the tools are missing.
2. **Amendments hand back to the spec session** (AC5, AC6, AC11, AC13): the explicit request, waiting, and the fresh-session fallback.
3. **Measure it** (AC8, AC9): E11 gains the handover, hand-back and cost cases, and design §8 records the new default.

## Behaviour rules

1. **Where it applies (D5, A2, A4, A15).** The phases run in separate sessions when the work is a Medium or High work item and the session has `create_session`. Epic and feature stages (`explore`, architecture, `planning-features`, `specifying-features`) run in the session the owner started, as today; phase sessions start per Medium or High work item. Low, Small and Trivial work, and any session without the Claude Code Remote tools (a local CLI, Copilot, Codex, pi), run every phase in one session as today.
2. **The hub (D1).** The session where the owner starts the work is the hub. It triages, writes the triage record, and then creates one phase session at a time. It doesn't run a phase itself. The four phase sessions are:
   - **spec:** `design`, up to the spec's gate;
   - **plan:** `writing-plans`, up to its reviews;
   - **execution:** the groups and their checkpoints;
   - **review and ship:** plan end, which covers the full suites, `reviewing-code`, `survivability` and `ship`.
3. **Create, then tell (D2).** The hub creates the next session without asking. It then tells the owner the session's link, which phase it runs, and that questions are answered there.
4. **Handover contract.** A phase session's first message gives it, in this order:
   - a check that `resistance-engine:*` is listed at the hub's plugin version, with an instruction to stop and say so if it isn't (A3);
   - the triage line;
   - the spec and plan paths;
   - the branch;
   - the gates;
   - what to report to the hub when it finishes or is blocked.

   The session it hands over from pushes the branch first, and the new session starts on it.
5. **The spec owner is in a file.** The spec session writes its own id in the spec header's `**Spec session:**` line in its first spec commit; a fallback session (rule 11) replaces it in its first commit. A phase session reads that line from the pushed branch when it needs the owner, rather than trusting its first message. Only the recorded owner amends the spec (R10).
6. **One writer (A9, Q4).** Only the current phase session pushes to the branch. The spec session pushes only during an amendment. From sending an amendment request until it pulls the signed-off amendment, the requester makes no commits or pushes (R1).
7. **Handover points are read from files (R9).** The hub moves to the next phase only when the pushed branch shows the gate has passed:
   - spec: the class's approval in the spec header (`[SPEC-APPROVED]` for High);
   - plan: an approved `PLAN_SELF_REVIEW` entry for the item in `.review_log.jsonl`, logged after the plan's last commit;
   - execution: the last group's `CHECKPOINT_REVIEW` entry;
   - review and ship: the item's run record in `.run_records.jsonl`.

   A phase session's report is a prompt to check, not evidence.
8. **The hub acts on turns (R8).** The hub gets a turn when a phase session messages it or the owner writes. It then confirms the state with `get_session`, `list_events` filtered to the kinds it needs, and the branch. It doesn't poll, sleep or schedule a wait, and it reads no transcripts of phase work, so its context stays small (A10).
9. **Bounded creation (R4, Q7).** Only the session the owner started becomes a hub. A session that is itself a phase session or a shard child runs its phases in-session. The hub creates at most one session per phase per work item, plus at most one fallback amendment session (rule 11). Shard child sessions are created only by the session running execution, at most one per shard in the approved shard map. A session beyond these needs the owner.
10. **Amendments ping back (D4, R6).** When a phase session finds a gap that needs a spec amendment (any source the amendment rule lists), it:
    - stops all its work on the branch (rule 6);
    - writes the evidence to a file on the branch and pushes it;
    - checks with `get_session` that the spec session is live;
    - sends it a request: the decision needed, the evidence path, and "message me when the amended spec is signed off";
    - tells the owner to open the spec session and answer there, tells the hub, and waits.

    It never amends the spec itself. The owner's own message in the spec session is what starts the amendment, which runs under `specifying-work-items` with the owner's sign-off as today. The spec session pushes the amendment and messages the requester, which pulls and resumes.
11. **Fallback (D3).** If the spec session is archived, the send fails, or the owner says the spec session can't take the amendment, the requester asks the hub for a fresh session to run it. The hub creates that session, which records itself as the spec owner (rule 5) and hands back the same way. The requester doesn't amend in place.
12. **Only the owner signs off (R5, Q8).** Answers to spec questions and sign-offs count only as the owner's own message in the session running the spec or the amendment. A message from another session saying the owner decided something is not a sign-off, and the hub and the requester don't pass answers on.
13. **Tallies live in the tracker (R2, Q5).** The execution session writes every plan field `ship` needs to the tracker: per group, the model, attempts and tokens; per task, the attempts, tier and escalations; and the plan's `plan_changes` and `slips`. The review-and-ship session's `ship` writes the run record from the tracker and `.review_log.jsonl`. A field the tracker doesn't have is written as unknown, never estimated.
14. **Clean-up (R12).** Once the run record shows `ship` finished (rule 7), the hub lists the item's sessions for the owner to archive, naming any still waiting on an amendment. It doesn't archive them itself.
## Capability grounding

- Resume from files: `skills/build/SKILL.md:48` and `skills/design/SKILL.md:34` ("After compaction … the triage record and the approval tags in the files say which step you're at"). `executing-plans` has no such line; its state is the tracker (per-group tallies) and the commits.
- Amendment routing today: `skills/writing-plans/SKILL.md:43`, `skills/executing-plans/SKILL.md:66` (PLAN_HOLE), `skills/executing-plans/references/subagents.md:17`, `skills/writing-plans/references/testing.md:42` and `skills/writing-plans/references/trust-boundary.md:31` all send a gap "back to the spec as an amendment". `specifying-work-items` "Amending an approved spec" defines the steps. None names a session.
- Child sessions in skills today: none. The only mention is the `silent-child-session` friction kind (`skills/recording-runs/SKILL.md:222`, `skills/recording-runs/scripts/review-log.py:132`). Design §8 (`docs/design/skill-architecture.md:356-391`) describes the mode, including a "Handover between long phases" row and a handover contract, but no skill implements it. §19 lists "Child sessions for every phase" as rejected.
- Reviewer output: every agent returns its report into the session that dispatched it (`agents/auditor.md:32-41`, `agents/risk-assessor.md:25-30`), which writes the results into the spec, the plan and the review log.
- `ship` Step 1b writes one run record from the review log and from "your tallies during execution" (`skills/ship/SKILL.md:46-60`). `recording-runs` defines `tokens` as `{phase: count}`, `{}` when not known (`:197`).
- E11 today covers only parallel shards (`evals/e11-child-sessions/procedure.md`). Manual cases need only `procedure.md` (`tests/test_evals_layout.py:68`).
- Session lineage is capped at depth 8 (`get_session`: `lineage.limit`). A hub with four phase children uses depth 2.

## Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | The state a phase needs already lives in files: the triage line, approval tags, plan, `.review_log.jsonl`, run records, tracker and branch. A fresh session can resume from them. | VERIFIED | Low | build/design "After compaction"; the #132 `design` → `build` handover worked | revert |
| A2 | Child sessions exist only where the Claude Code Remote tools do. Without them, all phases run in one session. | VERIFIED | Low | design §2 table, "Child session" row | revert |
| A3 | A child has the plugin only if its environment's setup script installs it, and without it the child would run with no gates. A child installs from `main` at setup, so a release mid-item can change its gates. The handover's first instruction checks the plugin and its version (rule 4). | UNVERIFIED for child sessions: the 2026-12-05 evidence is a top-level session, and the child check it asked for isn't recorded; E11 checks it | Medium | #52, 2026-12-05 comment on #63 | drop the check |
| A4 | Only Medium and High work items get phase sessions, because a cold start costs more than Low or Small work (design §8, "Not for"). | UNVERIFIED | Medium | design §8 | change the threshold in `child-sessions.md` |
| A5 | There are four phase sessions, split as rule 2 says. | UNVERIFIED | Medium | 2026-12-20 comment's list | move a boundary |
| A6 | A cold start is cheap next to the context it replaces: about 60k tokens of cache write (about $0.40 at Opus input rates), against #107 S2's re-read of 150k–370k tokens per call. The risk is lost knowledge, which A1's files must carry. | UNVERIFIED | Medium | 2026-12-20 table | AC8 measures it; revert the default |
| A8 | A spec session treats a peer's request as information and starts the amendment only on the owner's own message (rule 10). That is safe because an amendment lands only with the owner's sign-off. | VERIFIED | Low | `specifying-work-items`, "Amending an approved spec" step 3 | revert |
| A9 | One session writes the branch at a time (rule 6), by convention rather than enforcement. | UNVERIFIED | Medium | nothing enforces single-writer | revert |
| A10 | The hub stays lean because it runs no phase work. Writing reviewer reports to files is not needed: they land in short-lived phase sessions. | UNVERIFIED | Medium | grounding: reports return to the dispatching session | add report files if E11 shows phase sessions near compaction |
| A11 | E11's cost case runs one Medium notes-service item twice, once with phase sessions and once in a single session, and compares summed `get_session` usage. Whether `usage` includes subagents is open (#185). | UNVERIFIED | Medium | #185 body | change the procedure |
| A12 | A friction kind for a hand-back that didn't happen belongs to `recording-runs` (#185's session) and is raised there. | VERIFIED | Low | `skills/recording-runs/SKILL.md:222` | add the kind here instead |
| A13 | The fallback triggers on what can be observed (archived, a failed send) or on the owner's word, not on a timer or a guess from `list_events` (rule 11). | UNVERIFIED | Medium | a delivered message starts a turn, so "no turn" can't be observed reliably | add a wait time |
| A15 | Epic and feature stages stay in the owner's session (rule 1): they are conversations with the owner, and the issue's evidence is about work-item phases. | UNVERIFIED | Medium | 2026-12-20 comment lists only work-item phases | extend rule 1 |
| A14 | A phase session can reach a sibling by id with `get_session` and `send_message` (the hub is every phase session's parent, so requester and spec session are siblings). If it can't, the request goes through the hub. | UNVERIFIED | Medium | proven cases used `@parent` only | route every request through the hub |

**Applied unless you object:** A3, A4, A5, A6, A9, A10, A11, A13, A14, A15, and rules 7, 8 and 14 (from the risk-assessor's R8, R9 and R12).

## Risk

Risk: High. Lenses: ai-and-model, availability-and-cost.

**Who could be harmed, and how.** The owner, through their usage limit and their work. Sessions could be created and left running. Two sessions could write one branch. A phase could run without its gates in a child that lacks the plugin. A spec could change without the owner through a request passed between sessions. No outside attacker: every message a session receives comes from the owner's own sessions, and peer messages stay information (A8).

**Must never happen:**
- A phase session runs without the plugin's gates (rule 4, AC3).
- The hub creates sessions without bound (rule 9, AC10).
- Two sessions push to the branch at once, so review-log lines are lost in a conflict (rule 6, AC11).
- The run record loses plan fields or invents them (rule 13, AC12).
- A spec changes without the owner's own sign-off in the spec session (rule 12, MNC2, AC13).
- A later phase amends the spec in its own context (rules 10 and 11, AC5, AC6).

**Accepted risks:** proposed in Q6: the spend of phase sessions created without asking (D2), bounded by rule 9, until AC8 measures it. Waiting for the owner.

## Acceptance criteria

- **AC1.** Given a cloud session with `create_session` and a Medium work item, when the owner runs `/build`, then the hub triages it and creates the spec, plan, execution and review-and-ship sessions in that order, one per phase. It creates each only after the pushed branch shows the previous phase's gate (rule 7), and gives the owner each link.
- **AC2.** Given a phase session the hub creates, when it receives its first message, then that message holds the plugin check, triage line, branch, gates and report-back instruction, the spec path from the plan session on and the plan path from the execution session on. For the plan session and later, the pushed spec header names the spec session.
- **AC3.** Given a phase session that doesn't list `resistance-engine:*`, when it starts, then it stops and says so, and the hub tells the owner and creates no later phase.
- **AC4.** Given a Low, Small or Trivial item, or a session without `create_session`, when the owner runs `/build`, then every phase runs in that one session.
- **AC5.** Given a live spec session, when a later phase session finds a gap that needs an amendment, then it stops pushing, sends the spec session a request naming the decision and the evidence path, tells the owner to answer there and doesn't edit the spec.
- **AC6.** Given a spec session that is archived or refuses the send, when an amendment is requested, then the hub creates one fresh session for it, that session records itself as the spec owner in the spec header, and the requester doesn't amend in place.
- **AC7.** Given running phase sessions, when the hub checks on them, then it acts on a turn a message or the owner starts, confirms with `get_session`, `list_events` and the branch, and runs no polling loop.
- **AC8.** Given E11's cost case, when it is run both ways on one item, then each arm's summed usage, in the fields #185 settles, is recorded in `docs/evidence/baselines.md`.
- **AC10.** Given a feature with N shards built by shard child sessions, when they run, then each shard child runs its phases in-session, no session but the owner's first one creates phase sessions, and no more shard children exist than the shard map lists.
- **AC11.** Given an amendment in progress, when the spec session pushes it, then the requester has pushed nothing since its request.
- **AC12.** Given an item that ran in phase sessions, when the review-and-ship session writes the run record, then `tasks`, `tiers`, `escalations`, `attempts`, `plan_changes` and `slips` match the tracker, and any field the tracker lacks is marked unknown.
- **AC13.** Given a requester's message saying the owner approved an amendment, when the spec session receives it, then the spec session still asks the owner for sign-off in its own conversation.
- **AC9.** Given the design document, when a reader opens §8 and §19, then §8 states the phase-per-session default for Medium and High in cloud sessions with its evidence, and §19 no longer rejects it.

## Must not change

- **MNC1.** Given a local CLI session (no `create_session`) and a Medium item, when `/build` runs, then design, plan, execution, review and ship run in that session with today's gates.
- **MNC2.** Given an approved spec, when it is amended in any session, then the steps are today's: a decision-log row, `check-spec.py`, the `risk-assessor` for High, self-review, audit and the owner's sign-off.
- **MNC3.** Given a Trivial change, when `/build` runs, then `build` steps 4–7 run as today, in one session.
- **MNC4.** Given a feature with independent shards, when they are built in parallel, then child sessions per shard work as design §8 describes.

## Non-goals

- Recording each session's usage in the run record: #185.
- A friction kind for a hand-back that didn't happen: raised on #185 (A12).
- Writing reviewer reports to files (A10).
- Splitting phases in harnesses without the Claude Code Remote tools.
- Changing how amendments are reviewed or approved (MNC2).

## Known issues

- **K1 (Medium).** Rule 13's "written as unknown" may not fit the run-record schema `review-log.py` validates (`recording-runs`, #185's area). Settle the shape with #185, or omit the absent fields.
- **K2 (Low).** If #185 hasn't settled its fields by plan time, AC8 records the raw `get_session` `usage` keys.
- **K3 (Low).** Rule 4's version check needs a way for a child to read its installed plugin version (`~/.claude/plugins/installed_plugins.json`).

## Open questions

- **Q1.** Answered: D1. **Q2.** Answered: D2. **Q3.** Answered: D3.
- **Q4 (R1, High).** While an amendment runs, who may push? Recommendation: rule 6 as written. The requester stops all pushes from request to pull. Alternatives: the amendment goes on its own branch, which the requester merges; or accept a possible conflict in `.review_log.jsonl`.
- **Q5 (R2, High).** Rule 13 makes the execution session write every plan field `ship` needs to the tracker. Recommendation: accept rule 13. The alternative is to accept losing those fields from run records for phase-session items.
- **Q6 (R3, High).** D5 turns the default on before AC8 has measured anything. Recommendation: keep it on, and accept the spend as a named risk with rule 9 as its bound, because a cold start costs about $0.40 against $109 for one long session (A6). The alternative is opt-in until E11's cost case shows the phase-session arm costs less, including an amendment run in an idle spec session.
- **Q7 (R4, High).** Only the owner's first session becomes a hub (rule 9). Recommendation: accept it. The alternative is to let shard children act as hubs under a cap per run.
- **Q8 (R5, High).** Only the owner's own message in the spec session counts as an answer or a sign-off (rule 12). Recommendation: accept it. It restates `specifying-work-items` step 3 for sessions.
## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | A hub orchestrator, the session where the work starts, creates each phase session. | A chain of sessions, each creating its successor: the owner chose one place to look. | Owner, 2026-12-20 | none | — |
| D2 | The hub creates each phase session without asking, then tells the owner its link. | Asking at each handover: four prompts per item. | Owner, 2026-12-20 | rule 9 bounds it | — |
| D3 | When the spec session can't take an amendment, a fresh session runs it. | Amending in place: that is the long-context case this item removes. | Owner, 2026-12-20 | none | — |
| D4 | An amendment pings back to the earlier session that owns the spec. | The requesting session amends (#132's behaviour). | Owner, 2026-12-20 | none | — |
| D5 | A fresh session per phase is the default for Medium and High work in cloud sessions, reversing design §19's "Child sessions for every phase" non-goal. | One session for all phases: #107 S2 cost $109. | Owner, #63 comment 2026-12-20 | A4 threshold | — |
