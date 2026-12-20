# A fresh session per phase, with amendments handed back to the spec session (#63, part of #47 step 10)

Triage: Work item. Risk: High. Lenses: ai-and-model, availability-and-cost. Starts at: specifying-work-items.
**Status:** Draft. Q1–Q3 answered by the owner (D1–D3); waiting for review and `[SPEC-APPROVED]`.
**Shards:** one document. The hand-back rule is part of the handover contract (the handover prompt names the session that owns the spec), so neither can be reviewed or reverted alone. The E11 measurement is a slice of this spec; its usage fields follow #185 once that settles.

## Problem

A Medium or High work item runs every phase in one session today: spec, risk assessment, audits, plan, execution, code review, survivability and ship. In a cloud session that context sits at 150k–370k tokens, and every tool call re-reads it. forrest-assistant #107 S2 did exactly this. It reached 265M cache-read tokens and $109 in about 24 hours: 97% of its tokens were cache reads, about 240 read per output token. Waiting on owner answers let the cache expire, and compactions rewrote it, which added 5.8M of cache writes (#63, 2026-12-20 comment).

Loop-backs make it worse. When a later phase finds a gap that needs a spec amendment, nothing says which session runs it, so the long build context does. On #132 the plan session ran the amendment itself, which took four hours and three rejected audits, while the spec session sat idle (#63, 2026-12-12 comment).

Phase state already lives in files: the triage line, approval tags, plan, review log, tracker and branch. A fresh session can start from them the way a session resumes after compaction (A1). This item owns where each phase runs and how an amendment gets back to the spec's owner. How each phase works stays as it is.

## Slices

1. **Phase sessions from a hub** (AC1–AC4, AC7): the hub, phase sessions, handover contract and plugin check, and the fallback to one session where the work is too small or the tools are missing.
2. **Amendments hand back to the spec session** (AC5, AC6): the explicit request, waiting, and the fresh-session fallback.
3. **Measure it** (AC8, AC9): E11 gains the handover, hand-back and cost cases, and design §8 records the new default.

## Behaviour rules

1. **Where it applies (D5, A2, A4).** The phases run in separate sessions when the work is a Medium or High work item and the session has `create_session`. Low, Small and Trivial work, and any session without the Claude Code Remote tools (a local CLI, Copilot, Codex, pi), run every phase in one session as today.
2. **The hub (D1).** The session where the owner starts the work is the hub. It triages, writes the triage record, and then creates one phase session at a time. It doesn't run a phase itself. The four phase sessions are:
   - **spec:** `design`, up to the spec's gate;
   - **plan:** `writing-plans`, up to its reviews;
   - **execution:** the groups and their checkpoints;
   - **review and ship:** plan end, which covers the full suites, `reviewing-code`, `survivability` and `ship`.
3. **Create, then tell (D2).** The hub creates the next session without asking. It then tells the owner the session's link, which phase it runs, and that questions are answered there.
4. **Handover contract.** A phase session's first message gives it, in this order:
   - a check that `resistance-engine:*` skills are listed, with an instruction to stop and say so if they aren't (A3);
   - the triage line;
   - the spec and plan paths;
   - the branch;
   - the gates;
   - the spec session's id, for amendments;
   - what to report to the hub when it finishes or is blocked.

   The session it hands over from pushes the branch first, and the new session starts on it.
5. **One writer (A9).** Only the current phase session changes the branch. The spec session stays the spec's owner until `ship`, and after handover it changes only the spec.
6. **The hub checks status itself.** It learns that a phase finished or is blocked from `get_session` and `list_events`, filtered to the kinds it needs, and doesn't wait on a message. It keeps only status, and it reads no transcripts of phase work, so its context stays small (A10).
7. **Bounded creation.** The hub creates at most one session per phase per work item, plus one per fallback amendment (rule 9). Creating a second session for the same phase needs the owner.
8. **Amendments ping back (D4).** When a phase session finds a gap that needs a spec amendment (any source the amendment rule lists), it does the following:
   - stops the work that depends on the gap;
   - writes the evidence to a file on the branch and pushes it;
   - checks with `get_session` that the spec session is live;
   - sends it an explicit request: the decision needed, the evidence path, "run the amendment", and "message me when the amended spec is signed off";
   - tells the owner to answer in the spec session, tells the hub, and waits.

   It never amends the spec itself. The spec session runs the amendment under `specifying-work-items`, with the owner's sign-off as today, pushes it, and messages the requester, which pulls and resumes.
9. **Fallback (D3).** The spec session may be archived, the send may fail, or the spec session may start no turn after the message (its `list_events` shows none). The requester then asks the hub for a fresh session to run the amendment. That session becomes the spec's owner and hands back the same way. The requester doesn't amend in place.
10. **Run records and tallies.** Each phase session records its per-group tallies (model, attempts, tokens) in the tracker, as `executing-plans` already requires. The review-and-ship session's `ship` reads them from there, and from `.review_log.jsonl`, to write the item's run record.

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
| A3 | A child has the plugin only if its environment's setup script installs it, and without it the child would run with no gates. The handover's first instruction checks this (rule 4). | VERIFIED (it can load); the check is a default | Medium | #52, 2026-12-05 comment on #63 | drop the check |
| A4 | Only Medium and High work items get phase sessions, because a cold start costs more than Low or Small work (design §8, "Not for"). | UNVERIFIED | Medium | design §8 | change the threshold in `child-sessions.md` |
| A5 | There are four phase sessions, split as rule 2 says. | UNVERIFIED | Medium | 2026-12-20 comment's list | move a boundary |
| A6 | A cold start is cheap next to the context it replaces: about 60k tokens of cache write (about $0.40 at Opus input rates), against #107 S2's re-read of 150k–370k tokens per call. The risk is lost knowledge, which A1's files must carry. | UNVERIFIED | Medium | 2026-12-20 table | AC8 measures it; revert the default |
| A8 | A spec session treats a peer's request as information. Acting on it is safe because an amendment lands only with the owner's sign-off. | VERIFIED | Low | `specifying-work-items`, "Amending an approved spec" step 3 | revert |
| A9 | One session writes the branch at a time (rule 5), by convention rather than enforcement. | UNVERIFIED | Medium | nothing enforces single-writer | revert |
| A10 | The hub stays lean because it runs no phase work. Writing reviewer reports to files is not needed: they land in short-lived phase sessions. | UNVERIFIED | Medium | grounding: reports return to the dispatching session | add report files if E11 shows phase sessions near compaction |
| A11 | E11's cost case runs one Medium notes-service item twice, once with phase sessions and once in a single session, and compares summed `get_session` usage. Whether `usage` includes subagents is open (#185). | UNVERIFIED | Medium | #185 body | change the procedure |
| A12 | A friction kind for a hand-back that didn't happen belongs to `recording-runs` (#185's session) and is raised there. | VERIFIED | Low | `skills/recording-runs/SKILL.md:222` | add the kind here instead |
| A13 | "Starts no turn" (rule 9) is read from `list_events`, after the hub or requester checks once the owner has had a chance to look. No timer is set. | UNVERIFIED | Medium | `list_events` returns turn events | add a wait time |

**Applied unless you object:** A3, A4, A5, A6, A9, A10, A11, A13.

## Risk

Risk: High. Lenses: ai-and-model, availability-and-cost.

**Who could be harmed, and how.** The owner, through their usage limit and their work. Sessions could be created and left running. Two sessions could write one branch. A phase could run without its gates in a child that lacks the plugin. A spec could change without the owner through a request passed between sessions. No outside attacker: every message a session receives comes from the owner's own sessions, and peer messages stay information (A8).

**Must never happen:**
- A phase session runs without the plugin's gates (rule 4, AC3).
- The hub creates sessions without bound (rule 7, AC1).
- A spec changes without the owner's sign-off because another session asked (rule 8, MNC2).
- A later phase amends the spec in its own context (rules 8 and 9, AC5, AC6).

**Accepted risks:** none.

## Acceptance criteria

- **AC1.** Given a cloud session with `create_session` and a Medium work item, when the owner runs `/build`, then the hub triages it and creates the spec, plan, execution and review-and-ship sessions in that order, one per phase, each after the previous one reaches its handover point, and gives the owner each link.
- **AC2.** Given a phase session the hub creates, when it receives its first message, then that message holds the plugin check, triage line, spec and plan paths, branch, gates, spec session id and report-back instruction, and the branch it names is pushed.
- **AC3.** Given a phase session that doesn't list `resistance-engine:*`, when it starts, then it stops and says so, and the hub tells the owner and creates no later phase.
- **AC4.** Given a Low, Small or Trivial item, or a session without `create_session`, when the owner runs `/build`, then every phase runs in that one session.
- **AC5.** Given a live spec session, when a later phase session finds a gap that needs an amendment, then it sends the spec session a request naming the decision and the evidence path, tells the owner to answer there and doesn't edit the spec.
- **AC6.** Given a spec session that is archived, refuses the send or starts no turn, when an amendment is requested, then the hub creates one fresh session for it and the requester doesn't amend in place.
- **AC7.** Given running phase sessions, when the hub checks on them, then it uses `get_session` and `list_events` rather than waiting for a message.
- **AC8.** Given E11's cost case, when it is run both ways on one item, then each arm's summed usage, in the fields #185 settles, is recorded in `docs/evidence/baselines.md`.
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

## Open questions

- **Q1.** Answered: D1. **Q2.** Answered: D2. **Q3.** Answered: D3.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | A hub orchestrator, the session where the work starts, creates each phase session. | A chain of sessions, each creating its successor: the owner chose one place to look. | Owner, 2026-12-20 | none | — |
| D2 | The hub creates each phase session without asking, then tells the owner its link. | Asking at each handover: four prompts per item. | Owner, 2026-12-20 | rule 7 bounds it | — |
| D3 | When the spec session can't take an amendment, a fresh session runs it. | Amending in place: that is the long-context case this item removes. | Owner, 2026-12-20 | none | — |
| D4 | An amendment pings back to the earlier session that owns the spec. | The requesting session amends (#132's behaviour). | Owner, 2026-12-20 | none | — |
| D5 | A fresh session per phase is the default for Medium and High work in cloud sessions, reversing design §19's "Child sessions for every phase" non-goal. | One session for all phases: #107 S2 cost $109. | Owner, #63 comment 2026-12-20 | A4 threshold | — |
