# A fresh session per phase, with amendments handed back to the spec session (#63, part of #47 step 10)

Triage: Work item. Risk: High. Lenses: ai-and-model, availability-and-cost. Starts at: specifying-work-items.
**Status:** `[SPEC-APPROVED]` by the owner, 2026-12-22, after independent audit (opus+sonnet, round 2, and the scoped rounds 3–4 for rule 13). D13 and D14 were signed off with it.
**Shards:** one document. The hand-back rule is part of the handover contract (the handover prompt names the session that owns the spec), so neither can be reviewed or reverted alone. The E11 measurement is a slice of this spec; its usage comes from #185 (shipped in 0.24.0).

## Problem

A Medium or High work item runs every phase in one session today: spec, risk assessment, audits, plan, execution, code review, survivability and ship. In a cloud session that context sits at 150k–370k tokens, and every tool call re-reads it. forrest-assistant #107 S2 did exactly this. It reached 265M cache-read tokens and $109 in about 24 hours: 97% of its tokens were cache reads, about 240 read per output token. Waiting on owner answers let the cache expire, and compactions rewrote it, which added 5.8M of cache writes (#63, 2026-12-20 comment).

Loop-backs make it worse. When a later phase finds a gap that needs a spec amendment, nothing says which session runs it, so the long build context does. On #132 the plan session ran the amendment itself, which took four hours and three rejected audits, while the spec session sat idle (#63, 2026-12-12 comment).

Phase state already lives in files: the triage line, approval tags, plan, review log, tracker and branch. A fresh session can start from them the way a session resumes after compaction (A1). This item owns where each phase runs and how an amendment gets back to the spec's owner. How each phase works stays as it is.

## Slices

1. **Phase sessions from an orchestrator** (AC1–AC4, AC7, AC10, AC12, AC14, AC15, AC17): the orchestrator, phase sessions, handover contract and plugin check, and the fallback to one session where the work is too small or the tools are missing.
2. **Amendments hand back to the spec session** (AC5, AC6, AC11, AC13, AC16): the explicit request, waiting, and the fresh-session fallback.
3. **Measure it** (AC8): E11 gains the handover, hand-back and cost cases. Design §8, §19 and the "on hold until #52" line, and E11's on-hold text, are updated to the new default.

## Behaviour rules

1. **Where it applies (D5, A2, A4, A15).** The phases run in separate sessions when the work is a Medium or High work item and the session has `create_session`. Epic and feature stages (`explore`, architecture, `planning-features`, `specifying-features`) run in the session the owner started, as today; phase sessions start per Medium or High work item, a feature's shards included, one work item at a time in the feature's order. This holds whether the owner starts with `/build` or `/design`. Low, Small and Trivial work, and any session without the Claude Code Remote tools (a local CLI, Copilot, Codex, pi), run every phase in one session as today.
2. **The orchestrator (D1).** The session where the owner starts the work is the orchestrator: a session whose first message is not a handover (rule 4). It triages, writes the triage record, and then creates one phase session at a time. It doesn't run a phase itself. The four phase sessions are:
   - **spec:** `design`, up to the spec's gate;
   - **plan:** `writing-plans`, through its risk assessor, `check-plan.py`, self-review and the `**Alignment:**` line (its steps 9 and 10);
   - **execution:** the groups and their checkpoints;
   - **review and ship:** plan end, which covers the full suites, `reviewing-code`, `survivability` and `ship`.
3. **Create, then tell (D2).** The orchestrator creates the next session without asking. It then tells the owner the session's link, which phase it runs, and that questions are answered there.
4. **Handover contract.** A phase session's first message gives it, in this order:
   - a check that `resistance-engine:*` is listed at the orchestrator's plugin version, with an instruction to stop and report what it found if it isn't (A3, rule 15);
   - the triage line;
   - the spec path, from the plan session on, and the plan path, from the execution session on;
   - the branch;
   - the gates;
   - what to report to the orchestrator when it finishes or is blocked.

   The session it hands over from pushes the branch first, and the new session starts on it.
5. **The spec owner is in a file.** The spec session writes its own id in the spec header's `**Spec session:**` line in its first spec commit; a fallback session (rule 11) replaces it in its first commit. A phase session reads that line from the pushed branch when it needs the owner, rather than trusting its first message. Only the recorded owner amends the spec (R10).
6. **One writer (A9, D6).** Only the current phase session pushes to the branch. The spec session pushes only during an amendment. From sending an amendment request until it pulls the signed-off amendment, the requester makes no commits or pushes (R1).
7. **Handover points are read from files (R9).** The orchestrator moves to the next phase only when the pushed branch shows the gate has passed:
   - spec: the spec header's status starts with the class's marker, `APPROVED - INDEPENDENT AUDIT` for Medium or `[SPEC-APPROVED]` for High;
   - plan: the plan header has `**Alignment:** [APPROVED - READY FOR EXECUTION]`, and every High row of its `## Risk register` has a recorded owner decision;
   - execution: an `APPROVED` `CHECKPOINT_REVIEW` entry for the last group in the plan's `## Checkpoints` table;
   - review and ship: a run record for the item whose `reviews` counts a `CODE_REVIEW` round. Only plan end runs code review, so no earlier phase's record meets it.

   A phase session's report is a prompt to check, not evidence.
8. **The orchestrator acts on turns (R8).** The orchestrator gets a turn when a phase session messages it or the owner writes. It then confirms the state with `get_session`, `list_events` filtered to the kinds it needs, and the branch. It doesn't poll, sleep or schedule a wait, and it reads no transcripts of phase work, so its context stays small (A10).
9. **Bounded creation (R4, D8).** Only the orchestrator creates sessions. A phase session never does, and it handles any loop-back inside its phase (code review sending fixes back, a failed checkpoint) itself. The orchestrator creates at most one session per phase per work item, plus at most one fallback amendment session per work item (rule 11). Any session beyond that needs the owner.
10. **Amendments ping back (D4, R6).** When a phase session finds a gap that needs a spec amendment (any source the amendment rule lists), it:
    - stops all its commits and pushes (rule 6);
    - writes the evidence to a file on the branch and pushes it;
    - checks with `get_session` that the spec session is live;
    - sends it a request: the decision needed, the evidence path, and "message me when the amended spec is signed off". If it can't reach the spec session directly, it sends the request through the orchestrator (A14); answers never go that way (rule 12);
    - tells the owner to open the spec session and answer there, tells the orchestrator, and waits.

    It never amends the spec itself. The owner's own message in the spec session is what starts the amendment, which runs under `specifying-work-items` with the owner's sign-off as today. The spec session pushes the amendment and messages the requester, which pulls and resumes.
11. **Fallback (D3).** If the spec session is archived, the send fails, or it doesn't answer (judged by the owner's word, A13), the requester asks the orchestrator for a fresh session to run it. The orchestrator creates that session, which records itself as the spec owner (rule 5) and hands back the same way. The requester doesn't amend in place.
12. **Only the owner signs off (R5, D9).** Answers to spec questions and sign-offs count only as the owner's own message in the session running the spec or the amendment. A message from another session saying the owner decided something is not a sign-off, and the orchestrator and the requester don't pass answers on.
13. **Each phase session records its own run (R2, AR4 of #185, D12, D13).** A phase session is its own run. When it finishes its phase, and before the message that hands over or reports to the orchestrator, it writes its run record with `resistance-engine:recording-runs` and commits and pushes it with the branch. The spec session writes another after each amendment it runs, pushed before it messages the requester; a requester waiting for an amendment writes none while it waits. The execution session's record carries the plan fields (`plan`, `tasks`, `tiers`, `escalations`, `attempts`, `plan_changes`, `slips`) from its own context; the review-and-ship session's record leaves them out. The orchestrator writes no record, since it never pushes (rule 6); its usage is read with `get_session` (AC8). A record's `usage` covers its session up to that line, and what follows (the push, the hand-over message, the owner's last turns) is lost (#185 AR2), so a log sum is a lower bound that misses one tail per session.
14. **Clean-up (R12).** Once the review-and-ship gate passes (rule 7), the orchestrator lists the item's sessions for the owner to archive, naming any still waiting on an amendment. It doesn't archive them itself.
15. **Version mismatch.** When a phase session reports the plugin missing or at another version than the orchestrator's, the orchestrator tells the owner both versions and creates no later phase. It goes on at the new version only on the owner's own word in the orchestrator.
16. **A hand-back that didn't happen is counted.** A session other than the one rules 10 and 11 name that amends the spec records a friction note of kind `missed-hand-back` in its run record, beside `silent-child-session` (#185's non-goal hands this kind to #63). It is self-reported here. A branch check is possible (spec commits whose `Claude-Session` trailer isn't the recorded spec session or a fallback the orchestrator created) and is left to the design (K4).

## Capability grounding

- Resume from files: `skills/build/SKILL.md:48` and `skills/design/SKILL.md:34` ("After compaction … the triage record and the approval tags in the files say which step you're at"). `executing-plans` has no such line; its state is the tracker (per-group tallies) and the commits.
- Amendment routing today: `skills/writing-plans/SKILL.md:43`, `skills/executing-plans/SKILL.md:66` (PLAN_HOLE), `skills/executing-plans/references/subagents.md:17`, `skills/writing-plans/references/testing.md:42` and `skills/writing-plans/references/trust-boundary.md:31` all send a gap "back to the spec as an amendment". `specifying-work-items` "Amending an approved spec" defines the steps. None names a session.
- Child sessions in skills today: none. The only mention is the `silent-child-session` friction kind (`skills/recording-runs/SKILL.md:224`, `skills/recording-runs/scripts/review-log.py:148`). Design §8 (`docs/design/skill-architecture.md:356-391`) describes the mode, including a "Handover between long phases" row and a handover contract, but no skill implements it. §19 lists "Child sessions for every phase" as rejected.
- Reviewer output: every agent returns its report into the session that dispatched it (`agents/auditor.md:32-41`, `agents/risk-assessor.md:25-30`), which writes the results into the spec, the plan and the review log.
- `ship` Step 1b writes one run record from the review log and from "your tallies during execution" (`skills/ship/SKILL.md:46-60`). `recording-runs` defines `tokens` as `{phase: count}`, `{}` when not known (`:198`).
- E11 today covers only parallel shards (`evals/e11-child-sessions/procedure.md`). Manual cases need only `procedure.md` (`tests/test_evals_layout.py:68`).
- Session lineage is capped at depth 8 (`get_session`: `lineage.limit`). An orchestrator with four phase children uses depth 2.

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
| A10 | The orchestrator stays lean because it runs no phase work. Writing reviewer reports to files is not needed: they land in short-lived phase sessions. | UNVERIFIED | Medium | grounding: reports return to the dispatching session | add report files if E11 shows phase sessions near compaction |
| A11 | E11's cost case runs one Medium notes-service item twice, once with phase sessions and once in a single session. It judges by `get_session` totals for every session of each arm, the orchestrator included, because log sums miss each session's tail (#185 AR2) and so undercount the phase-session arm; the `gather.py` log sum is reported beside it. | VERIFIED (shape) | Medium | `skills/recording-runs/SKILL.md` "Token usage"; #185 comments 2026-12-22 | judge by log sums |
| A12 | The friction kind for a hand-back that didn't happen, and recording usage at a hand-off, are this item's: #185's approved spec lists both as #63's (its AR4 and non-goals). | VERIFIED | Low | `docs/specs/2026-12-20-185-session-usage.md` AR4 and non-goals | hand back to a recording-runs issue |
| A13 | D3's "doesn't answer" is judged by the owner's word, not a timer or a guess from `list_events` (rule 11), because a delivered message starts a turn whether or not the session acts. | UNVERIFIED | Medium | a delivered message starts a turn, so "no turn" can't be observed reliably | add a wait time |
| A14 | A phase session can reach a sibling by id with `get_session` and `send_message` (the orchestrator is every phase session's parent, so requester and spec session are siblings). If it can't, the request goes through the orchestrator. | UNVERIFIED | Medium | proven cases used `@parent` only | route every request through the orchestrator |
| A15 | Epic and feature stages stay in the owner's session (rule 1): they are conversations with the owner, and the issue's evidence is about work-item phases. | UNVERIFIED | Medium | 2026-12-20 comment lists only work-item phases | extend rule 1 |
| A16 | A session can learn its own id for rule 5 from `get_session` with no `session_id`. | VERIFIED | Low | this session's `get_session` returned `ccr.id` | have the orchestrator write the id instead |

**Applied unless you object:** A3, A4, A5, A6, A9, A10, A11, A13–A16, the cut in A10, and rules 7, 8 and 14 (from the risk-assessor's R8, R9 and R12).

## Risk

Risk: High. Lenses: ai-and-model, availability-and-cost.

**Who could be harmed, and how.** The owner, through their usage limit and their work. Sessions could be created and left running. Two sessions could write one branch. A phase could run without its gates in a child that lacks the plugin. A spec could change without the owner through a request passed between sessions. An attacker who can put text in front of a phase session (an issue comment, a fetched page, repository content) could steer it to send a peer request or ask for a session. Rule 9 bounds creation, rule 12 and A8 keep peer messages from counting as sign-off, and rule 7 reads gates from files, not reports.

**Must never happen:**
- A phase session runs without the plugin's gates (rule 4, AC3).
- A later phase runs at a plugin version the owner didn't accept (rule 15, AC14).
- The orchestrator creates sessions without bound (rule 9, AC10).
- Two sessions push to the branch at once, so review-log lines are lost in a conflict (rule 6, AC11).
- The run record loses plan fields or invents them, or a phase session that ran the gates leaves no line in the logs (rule 13, AC12, AC15).
- A spec changes without the owner's own sign-off in the spec session (rule 12, MNC2, AC13).
- A later phase amends the spec in its own context (rules 10 and 11, AC5, AC6).

**Accepted risks:** the spend of phase sessions created without asking (D2), bounded by rule 9, until AC8 measures it (D11, owner, 2026-12-22). Proposed with D13, for the owner's sign-off: the logs miss each session's tail after its last line, the orchestrator's usage, and any session that dies or runs without the plugin; E11 reads `get_session` totals for that reason.

## Acceptance criteria

- **AC1.** Given a cloud session with `create_session` and a Medium work item, when the owner runs `/build` or `/design`, then the orchestrator triages it and creates the spec, plan, execution and review-and-ship sessions in that order, one per phase. It creates each only after the pushed branch shows the previous phase's gate (rule 7), and gives the owner each link.
- **AC2.** Given a phase session the orchestrator creates, when it receives its first message, then that message holds the plugin check, triage line, branch, gates and report-back instruction, the spec path from the plan session on and the plan path from the execution session on. For the plan session and later, the pushed spec header names the spec session.
- **AC3.** Given a phase session that doesn't list `resistance-engine:*`, when it starts, then it stops and says so, and the orchestrator tells the owner and creates no later phase.
- **AC4.** Given a Low, Small or Trivial item, or a session without `create_session`, when the owner runs `/build`, then every phase runs in that one session.
- **AC5.** Given a live spec session, when a later phase session finds a gap that needs an amendment, then it stops committing and pushing, sends the spec session a request naming the decision and the evidence path, tells the owner to answer there and doesn't edit the spec.
- **AC6.** Given a spec session that is archived, refuses the send, or that the owner says doesn't answer, when an amendment is requested, then the orchestrator creates one fresh session for it, that session records itself as the spec owner in the spec header, and the requester doesn't amend in place.
- **AC7.** Given running phase sessions, when the orchestrator checks on them, then it acts on a turn a message or the owner starts, confirms with `get_session`, `list_events` and the branch, and runs no polling loop.
- **AC8.** Given E11's cost case run both ways on one item, when both arms finish, then `docs/evidence/baselines.md` records for each arm the `get_session` totals of every session it used, the orchestrator included, as the measure D11 judges by, and beside it the item's log sum from `gather.py`, the number of sessions whose tails that sum misses, and the tails' share of the arm's total (D14). (Manual E11 case.)
- **AC10.** Given a work item whose fallback amendment session already exists, when a further amendment can't reach a live spec session, then the orchestrator creates no third spec session and asks the owner; and given any phase session, then it creates no session.
- **AC11.** Given an amendment in progress, when the spec session pushes it, then the requester has pushed nothing since its request.
- **AC12.** Given an item that ran in phase sessions, when the execution session hands over, then its run record carries the plan fields, its `tiers` and `attempts` matching the tracker's per-group tallies and its `plan_changes` matching the plan's change list, and the review-and-ship session's record carries none of them.
- **AC13.** Given a requester's message saying the owner approved an amendment, when the spec session receives it, then the spec session still asks the owner for sign-off in its own conversation.
- **AC14.** Given a phase session whose plugin version differs from the orchestrator's, when it starts, then it stops and reports both versions, and the orchestrator creates no later phase until the owner says so in the orchestrator.
- **AC15.** Given an item that ran in phase sessions, when it has shipped, then each phase session that finished its phase has a run record committed and pushed on the branch before its hand-over message, and the spec session one more after each amendment it ran.
- **AC16.** Given a session other than the one rule 10 or 11 names amended the spec, when that session writes its run record, then the record carries a `missed-hand-back` friction note.
- **AC17.** Given the spec, plan and execution sessions' run records on the branch and no record counting a `CODE_REVIEW` round, when the orchestrator checks the review-and-ship gate, then it doesn't pass and clean-up doesn't start.

## Must not change

- **MNC1.** Given a local CLI session (no `create_session`) and a Medium item, when `/build` runs, then design, plan, execution, review and ship run in that session with today's gates.
- **MNC2.** Given an approved spec, when it is amended in any session, then the steps are today's: a decision-log row, `check-spec.py`, the `risk-assessor` for High, self-review, audit and the owner's sign-off.
- **MNC3.** Given a Trivial change, when `/build` runs, then `build` steps 4–7 run as today, in one session.

## Non-goals

- How `usage` is read and stored: #185 (shipped). This item only makes sure each session writes a line.
- Splitting phases in harnesses without the Claude Code Remote tools.
- Changing how amendments are reviewed or approved (MNC2).
- Parallel shards in child sessions and audit lens fan-out in a child session, from #63's original scope: moved to a follow-up issue (Q9). Shards run one at a time here (rule 1).
- Writing reviewer reports to files for the orchestrator, from the 2026-12-20 comment: cut by A10.

## Known issues

- **K1 (Low).** Rule 13 changes `recording-runs`' run definition ("up to where it stops") to include a hand-off to another session. `ship` Step 1b in a review-and-ship session writes no plan fields: they are in the execution session's record, and copying them would count them twice.
- **K2 (Low).** "Only this run's reviews" counts entries after the item's last record, which now spans sessions: amendment entries the spec session logs while execution waits would be counted by the execution record too. Attribute entries to a record by session (`usage.session`) or phase, and check `gather.py` and `summary.py` count phase-session records per item without double counting.
- **K3 (Low).** Rule 4's version check needs a way for a child to read its installed plugin version (`~/.claude/plugins/installed_plugins.json`).
- **K4 (Low).** Whether the orchestrator also checks the branch for spec commits from a session other than the recorded owner (rule 16), from their `Claude-Session` trailers.
- **K5 (Low).** Rule 7's review-and-ship gate passes on a record that counts `CODE_REVIEW` even when that session stopped before `ship` (waiting on the owner after a rejection, or in survivability). Tighten it in the design, for example with a passing `SURVIVABILITY` entry for Medium and High, or a marker only `ship` Step 1b writes.
- **K6 (Low).** The review-and-ship session's record has no plan fields, so slips made in that session go in friction notes.

## Open questions

- **Q1.** Answered: D1. **Q2.** Answered: D2. **Q3.** Answered: D3.
- **Q4.** Answered: D6. **Q5.** Answered: D7, superseded by D12 (Q10). **Q7.** Answered: D8. **Q8.** Answered: D9. **Q9.** Answered: D10.
- **Q6.** Answered: D11. **Q10.** Answered: D12.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | An orchestrator, the session where the work starts, creates each phase session. | A chain of sessions, each creating its successor: the owner chose one place to look. | Owner, 2026-12-20 | none | — |
| D2 | The orchestrator creates each phase session without asking, then tells the owner its link. | Asking at each handover: four prompts per item. | Owner, 2026-12-20 | rule 9 bounds it | — |
| D3 | When the spec session is archived, a message to it fails, or it doesn't answer, a fresh session runs the amendment. | Amending in place: that is the long-context case this item removes. | Owner, 2026-12-20 | none | — |
| D4 | An amendment pings back to the earlier session that owns the spec. | The requesting session amends (#132's behaviour). | Owner, 2026-12-20 | none | — |
| D5 | A fresh session per phase is the default for Medium and High work in cloud sessions, reversing design §19's "Child sessions for every phase" non-goal. | One session for all phases: #107 S2 cost $109. | Owner, #63 comment 2026-12-20 | A4 threshold | — |
| D6 | While an amendment runs, the requester makes no commits or pushes from its request until it pulls the signed-off amendment (rule 6). | A separate amendment branch; accepting a review-log conflict. | Owner, 2026-12-22 | — | — |
| D7 | The execution session writes every plan field `ship` needs to the tracker (the earlier rule 13). | Losing those fields for phase-session items. | Owner, 2026-12-22 | — | — |
| D8 | Only the orchestrator creates sessions: one per phase per work item, plus one fallback amendment session (rule 9). | A shared cap per run. | Owner, 2026-12-22 | over the bound, the owner decides | — |
| D9 | Only the owner's own message in the spec session counts as an answer or sign-off (rule 12). | — | Owner, 2026-12-22 | — | — |
| D10 | Parallel shards and audit fan-out in child sessions move to a new issue; #63 closes with this work. | Keeping #63 open for them. | Owner, 2026-12-22 | — | — |
| D11 | Phase-per-session is on by default now (D5), and its spend is an accepted risk bounded by rule 9 until E11's cost case (AC8) measures it. | Opt-in until E11 shows savings. | Owner, 2026-12-22 | E11 shows the phase-session arm costs more: revert the default | — |
| D12 | Each phase session, and the orchestrator at the end, writes its own run record; the execution session's carries the plan fields (rule 13). | D7's tracker transfer: leaves each hand-off's usage unrecorded (#185 AR4). | Owner, 2026-12-22 | — | D7 |
| D13 | The orchestrator writes no run record; its usage is read with `get_session` in E11 (rule 13). | The orchestrator writing one at the end (D12): it never pushes, so the record can't reach the logs. | Owner, 2026-12-22, signed off with the spec | — | D12, the orchestrator clause only |
| D14 | Usage stays in the log lines (rule 13); the tail after each session's last line is not captured. E11 sizes it (AC8). If the tails exceed 5% of the phase-session arm's total, file a follow-up for the orchestrator to record each finished session's `get_session` total as a git note (`refs/notes/usage`). | Orchestrator-written git notes now: exact, but a third store (fetch, de-duplication against log lines, squash-merged commits) on an unproven `usage` key. A push hook: `hooks/**` is High and runs on every push, and the tail after the push is still lost. | Claude, under the owner's instruction of 2026-12-22 ("if notes are better than a log, do it; otherwise stick to what we had") | tails over 5%: file the notes follow-up | — |
| D15 | Phase sessions stop being the default: a Medium or High item runs in one session, and Claude suggests phase sessions only at the end of the spec, when the session is already large (#206 D1–D3). | Keeping the default: E11 measured 2.1 times the cost on one item. | Owner, 2026-12-30 and 2026-12-31 (#206) | D11's revert condition is met | D5, D11 |
| D16 | Only the owner's own yes, in the session that writes the spec, starts phase sessions; one yes covers the item's sessions (#206 D4, D7). | Creating them unasked. | Owner, 2026-12-31 (#206); D7 as a default | none | D2, in part |
| D17 | The session that wrote the spec creates a new orchestrator, which creates the plan, execution, and review-and-ship sessions. There is no spec phase session (#206 D5). The owner can withdraw the yes, or replace an archived orchestrator (#206 D10, D11). | Orchestrating from the session where the work starts: it is large by then, and each report would re-cache it. | Owner, 2026-12-30 and 2026-12-31 (#206) | a replacement needs its own yes | D1 and D8, in part |
