# #185: Record each session's real usage in run records

**Status:** Draft, under review. Redesigned on 2026-12-22 after the owner's answers (D10, D11, D13, D18): usage is read mechanically from the session transcript, not from `get_session`, and written on each review entry and run record. The risk-assessor's High risks R1 and R4 are open questions Q8 and Q9; waiting for the self-review and audit of the redesign, then the owner's answers and approval.
**Triage:** Work item. Risk: High (floor: changes the stored shape of both append-only logs, `.review_log.jsonl` and `.run_records.jsonl`, which are never rewritten). Lenses: data-integrity, correctness, privacy. Starts at: specifying-work-items.
**Shards:** one document. #185 names no feature and the repo has no architecture model. The change is one behaviour (record usage) in one CLI (`review-log.py`, both of its writers), its reader (`gather.py`) and the `recording-runs` docs. No phase skill changes. About ten decisions are live, above the shard trigger's eight, but they settle one behaviour; the rest of the log is superseded history.
**Issue:** #185 (discovered from #63, whose E11 measurement consumes this shape).

## Problem

Run records can't say what an item cost. `tokens` is empty in every new-engine record the issue examined (forrest-assistant #107, 2026-12-13 to 2026-12-19), because a session doesn't know its own usage. The owner asked on 2026-12-20 whether #107 S2 cost more than the item before it, and the answer had to be pieced together from the session API by hand. #63 is about to move to a fresh session per phase to cut cost, and its E11 case needs per-phase figures to show whether that works.

The figures exist in the session's own transcript, message by message (T1–T5). This item has `review-log.py` read them itself whenever it writes a line. Every review entry carries the usage since the session's previous line, and the run record carries the rest. Phases end with a review entry, so the entries mark the phase boundaries closely enough (D18). The model calls nothing and copies nothing, so a phase gains no step (D10).

## Slices

1. **Usage on every line** (AC1–AC8, AC10–AC12, AC15, MNC1–MNC5): `append` and `run-record` read the session transcript and add `usage` to the line they write. This is shippable alone, and #63 can consume it.
2. **Usage in retrospectives** (AC9, AC13, AC14, MNC6): `gather.py` sums `usage` per item, per review phase and per agent type.

## Behaviour rules

- **R1 (D1, D18).** Usage goes in a new optional field `usage`, on both review entries and run records. `tokens` and the review entry's `--tokens` keep their shape and meaning.
- **R2 (D10).** `review-log.py` (`append` and `run-record`) finds the current session's transcript itself: the file named by the session id Claude Code gives the shell (T4), searched for under Claude Code's projects folder (honouring `CLAUDE_CONFIG_DIR`), never derived from the working directory, so a call from a linked worktree finds it too. It reads the subagent transcripts beside it (T3). The caller passes no figures. A `usage` field in a run record's input is refused, and `append` has no flag for one: only the CLI writes it.
- **R3 (D10, D13).** Each API message is counted once across the main transcript and every subagent transcript of the session, whatever the number of lines it spans (T2) and even when a fork's transcript copies it from its parent (T9). Its four token counts (input, output, cache read, cache write) are summed per model, the model being the one the message names (`message.model`), not the alias a subagent was requested with. No cost is recorded. The figures count only the calls the transcript shows (AR6).
- **R4 (D20, Q8).** A line covers the session's messages, main thread and subagents, after the session's previous line, or from the session's start when there is none. A message's time is the timestamp of its first transcript line, and each message belongs to exactly one window. A window with no messages gives `usage` with its window and no tokens: a true zero, not an estimate. Each line records its window: the session, the time of the first and the last message it counted. Where the previous line's end is kept so that a branch switch, a fresh branch or a worktree can't hide it is Q8. So a review entry holds what led up to that review, and a run record holds what came after the run's last entry.
- **R5 (D18).** There is no split inside a window. A run that stops with no review entry (a `design` run waiting on the owner before any self-review) has all its usage on the run record. Phase figures are as fine as the entries are.
- **R6 (D18, D19).** The main thread's tokens are given per model. Each subagent with messages in the window is listed on that line, with its agent type and its tokens per model for those messages. A subagent that outlives a line (one in the background) has its later messages on the next line, so nothing is lost or counted twice. A reviewer subagent's tokens therefore land on the entry logged after it.
- **R7 (D17).** Only numbers and these labels reach a line: session id, times, agent types and model names. No message text, tool input, subagent description or file path from the transcript is copied.
- **R8 (D15).** When the session id or the transcript can't be found, or nothing in the window can be read, the line is written without `usage`, and the CLI prints one line saying why. Nothing is estimated or written as zero. A transcript line that can't be parsed is skipped, and the warning gives the count.
- **R9 (D21).** A line whose window repeats one already read (a duplicate after a union merge or a cherry-pick) is counted once, and windows of one session that overlap are reported, not summed.
- **R10 (D16).** `gather.py` reports, for the lines in its scope, tokens per item, per review phase (the entry's main thread plus its subagents), for the run records' remainder, and per agent type, by model. A line without `usage` is counted as "no usage", never as zero.

## Capability grounding

- `review-log.py` has the subcommands `append`, `run-record` and `commit` (`review-log.py:545-569`). `validate_run_record` (`:459`) refuses unknown fields and requires `tokens` as `{str: int}` (`:484`). `OPTIONAL_RUN_RECORD_FIELDS` (`:138`) is where `usage` joins the record; `build_entry` (`:374`) is where it joins a review entry. Every phase that reviews logs an entry when the review ends (`recording-runs`, "Appending a review entry").
- `test_review_log_cli.py::test_schema_doc_matches_cli` pins the SKILL.md field table to the CLI's field lists.
- `gather.py` and `candidates.py` read run records with `.get` and tolerate extra fields. No script reads `tokens`.
- Models also read run records for cost: `skills/planning-features/references/standards.md:76` and `skills/specifying-features/references/standards.md:98` fit cost per plan and per task from `.run_records.jsonl`. With per-run figures in `usage`, those fits get real numbers. The cumulative-reading hazard that D9 answered is gone (D16).
- No new log file: `commit`, the PR gate, `changes.py`, `ship` and `configure` keep their two-log lists unchanged.

## Assumptions surface

### What was measured

| id | Fact | Status | Evidence |
|---|---|---|---|
| T9 | A fork's transcript copies one parent message (the same `message.id`); a running subagent's `meta.json` has no `finished` key; its `model` is the requested alias; a subagent's first lines can carry stale timestamps, but its assistant lines are in order; a subagent's shell has the parent's session id | VERIFIED | Risk-assessor's check of this session's 8 subagent folders, 2026-12-22 |
| F1–F3 | `get_session` returns cumulative `usage` including subagents, but only as of the last completed turn | VERIFIED | #185 comment of 2026-12-20. Kept as the reason D10 moved away from it |
| T1 | The session transcript (`<projects-dir>/<slug>/<session id>.jsonl`) has one line per content block of each assistant message, each with `message.id`, `message.model` and `message.usage` (`input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`), and a `timestamp` | VERIFIED | This session, 2026-12-22: 151 assistant lines, 70 message ids |
| T2 | Lines of one message repeat the same `usage` | VERIFIED | 48 split messages, 0 with differing usage |
| T3 | Subagents' transcripts are `<session id>/subagents/agent-<id>.jsonl`, with `agent-<id>.meta.json` giving `agentType`, `model`, `toolUseId` (the Agent call in the main transcript) and `finished`, which T9 qualifies | VERIFIED | 8 subagents of this session |
| T4 | Claude Code sets `CLAUDE_CODE_SESSION_ID` in the shell environment of the Bash tool; it names the transcript file | VERIFIED (cloud) | `env` in this session; the file name matches |
| T5 | Transcript totals agree with `get_session`: output 137k against 131k, cache read 15.8M against 15.6M. The gap is `get_session`'s one-turn lag | VERIFIED | Both read on 2026-12-22 |
| T7 | A local CLI session sets `CLAUDE_CODE_SESSION_ID` and keeps the same transcript layout | UNVERIFIED | Not testable from here. R8 covers it failing |

### Assumption log

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A10 | The window is "messages timestamped after the session's previous line" (R4) | VERIFIED (decided: D20, D19) | Medium, *applied unless you object* | D18 puts usage on every line, so the previous line is the boundary; T1 gives every message a timestamp | Change the window rule; the records name their window |
| A11 | Missing session id or transcript means no `usage` and one warning line (R8) | VERIFIED (decided: D15) | Medium, *applied unless you object* | Issue acceptance: "usage absent, not zero" | Revert R8 |
| A12 | `gather.py` sums per item, review phase and agent type (R10) | UNVERIFIED | Medium, *applied unless you object* | Issue scope: compare by cost and cost per phase | Revert |
| A15 | Duplicate windows count once and overlapping windows are reported (R9) | UNVERIFIED | Medium, *applied unless you object* | Union merges and cherry-picks can repeat lines | Revert R9 |
| A13 | Subagent descriptions are left out of the record (R7). They are model-written text, and the record is committed | UNVERIFIED | Medium, *applied unless you object* | Q7's answer (keep cost out of committed files) points the same way | Add a capped description field later |

## Risk

Risk: High (floor: a new stored shape in both append-only logs). Lenses: data-integrity, correctness, privacy.

**Who could be harmed, and how.**
- The owner and any plugin user would act on wrong figures. A transcript format change could make keys go missing and figures read as zero, or a message could be counted twice, and that would steer process decisions such as #63's.
- Anyone who can read a repository where the logs are committed sees what the record holds. The transcript holds the whole conversation, so any text copied out of it would be published.

**Must never happen.**
- Transcript text, tool input, a subagent description or a file path in a line (R7; AC6).
- A figure estimated or written as zero when the transcript gives none (R8; AC4, AC7).
- A message counted twice, within a line or across two lines of one session (R3, R4; AC2, AC3, AC11), or across branches (Q8; R9, AC13, AC14).
- A record valid today being refused, or `run-record` failing because a transcript is missing or bad (MNC1, R8; AC4, AC7).

**Accepted risks** (proposed for sign-off with the approval):
- **AR1.** The transcript format is Claude Code's, internal and undocumented. An update can change it. R8 turns an unreadable window into "no usage", and a fixture test pins the format the CLI expects. A change that keeps the keys but changes their meaning would go unnoticed.
- **AR2.** The messages after a session's last line, the run's final message among them, aren't counted. That is one or two messages per run.
- **AR3.** Other harnesses (Copilot CLI, Codex, pi) and any layout other than T1–T4 record no usage.
- **AR4** (owner, 2026-12-22). A session that hands off to another session without writing a run record leaves its usage unrecorded until it writes one. #63's handover owns this.
- **AR5.** Phase figures are only as fine as the review entries. A run with no entry has one figure, on its record (R5).
- **AR6.** `usage` counts only the calls the transcript shows. Some side calls, such as classifiers, aren't in it: on 2026-12-22, `get_session` gave 2,964 uncached input tokens against 318 in the transcript, while output and cache figures agreed within the one-turn lag. The figures are a slight lower bound, and the SKILL.md field table says so.

## Acceptance criteria

- **AC1.** Given a transcript where an auditor subagent ran and then the main thread logged an `INDEPENDENT_AUDIT` entry, when `append` writes it, then its `usage` holds the main thread's tokens per model since the session's previous line, and one subagent entry with agent type `resistance-engine:auditor`, its model as `message.model` names it, and its tokens.
- **AC2.** Given a message whose content spans three transcript lines with the same `usage`, when `run-record` runs, then that message's tokens are counted once.
- **AC3.** Given a session that already wrote a review entry with `usage`, when it writes a run record, then the record counts only messages after that entry's last counted message, and the two lines share no message.
- **AC4.** Given no `CLAUDE_CODE_SESSION_ID`, or no transcript for it, when `append` or `run-record` runs, then the line is written without `usage` and stderr has one line saying why.
- **AC5.** Given a run-record input that contains `usage`, when `run-record` runs, then it exits 2 and writes nothing.
- **AC6.** Given a transcript whose messages, tool inputs, `meta.json` descriptions and `cost-state` lines contain a marker string, when a line is written, then it doesn't contain the marker, `usage` holds only the keys R7 allows, and no key names a cost.
- **AC7.** Given a transcript with a line that isn't JSON, when `run-record` runs, then the line is skipped, the record is written, and the warning gives the count of skipped lines.
- **AC8.** Given a run that wrote no review entry, when its run record is written, then the record's `usage` covers the whole run since the session's previous line.
- **AC9.** Given item X with two review entries and a run record carrying `usage`, and one record without, when `gather.py --item X` runs, then it reports X's tokens per review phase, for the records' remainder, and per agent type by model, and says that one line has no usage.
- **AC10.** Given a background subagent with messages before and after an `append`, when the next line is written, then its earlier messages are on the entry and its later ones on the next line, and no message is on both.
- **AC11.** Given a fork whose transcript copies a parent message, when a line is written, then that message is counted once.
- **AC12.** Given an `append` run from a linked worktree of the checkout, or with `CLAUDE_CONFIG_DIR` pointing at another projects folder, when it writes the entry, then the entry has `usage`.
- **AC13.** Given the same line twice in a log after a union merge, when `gather.py` reads it, then it is counted once.
- **AC14.** Given two lines of one session whose windows overlap, when `gather.py` reads them, then it reports the overlap and doesn't sum the overlapping lines.
- **AC15.** Given a line written when no message of the session came after the previous line, when it is written, then its `usage` holds its window and no tokens.

## Must not change

- **MNC1.** Given the SKILL.md example record (`{"item_id": "fix-title-message", "skill": "build", …, "tokens": {}, "friction": []}`) and no session id in the environment, when `run-record` runs, with or without `--log`, then the line it writes is the input plus `ts`, as today.
- **MNC2.** Given a record without `tokens`, or with `tokens: {"planning": "x"}`, when `run-record` runs, then it exits 2, as today.
- **MNC3.** Given `append --tokens 85000`, when the entry is written, then it holds `"tokens": 85000`, as today.
- **MNC4.** Given an append and a run record, when `commit` runs, then it stages exactly `.review_log.jsonl`, `.run_records.jsonl` and, when it adds their union lines, `.gitattributes`, as today.
- **MNC5.** Given an `append` with no session id in the environment, when it runs, then the entry is the same as today's.
- **MNC6.** Given logs with no `usage`, when `gather.py` runs in any scope, then its output is the same as today's apart from the "no usage" count.

## Non-goals

- `get_session`, readings taken by the model, the sidecar log and cost in dollars (D10, D11, D13).
- A split inside a window, by phase-skill loads or otherwise (R5).
- Attributing the fixes a review prompts to that review (owner, 2026-12-22). A review's own cost is its subagent on its entry. The fixes are the writer's work and land on the session's next line. A self-review run in context, with no fork, has no separate figure.
- Changes to the phase skills: no step is added.
- Estimating usage for other harnesses or layouts (AR3).
- #63's E11 measurement, its handover rules, and the friction kind for a hand-back that didn't happen (proposed on #63, 2026-12-12), which #63 owns. What #63 can rely on: each session's record covers that session, so per-session figures add up across sessions.
- Judging cost in retrospectives (proposals, thresholds). `gather.py` only sums (R10).
- Rewriting existing records.

## Open questions

High risks from the risk-assessor's second pass (its R1 and R4). Each goes to the owner with the approval request, with a recommendation.

- **Q8 (risk R1): where the end of the previous line is kept.** Under `committed` the logs are per branch. A session that moves to a fresh branch (the next item, a retrospective marker's branch, a worktree under `main-checkout`) can't see its earlier lines, so its next line would count the whole session again, and after both merge the double count is permanent. The options:
  - **(a) Recommended.** The CLI keeps a small cursor file per session beside the session's transcript, outside the repository: the end of the last window it wrote. Every branch and worktree of the session sees it, and it lives exactly as long as the transcript. If it is missing, the CLI falls back to the newest line of the session in the logs it can see. R9's overlap report catches what that misses.
  - **(b)** Read the CLI's own previous output back from the transcript's tool results. This needs no new file, but it breaks when output was piped away or cut short.
  - **(c)** Keep the cursor in the logs only, and accept the double counts across branches. R9 reports them rather than summing them.
- **Q9 (risk R4): what labels are committed.** Lines would carry Claude Code's local session id (an opaque UUID, not the claude.ai session link) and the agent type of each subagent, including a user's own agent names. A public repository publishes both. The options:
  - **(a) Recommended.** Accept both. The id grants no access and only matches lines, and agent types are labels the user chose.
  - **(b)** Store a short hash of the session id, and record only built-in and plugin agent types (others as `custom`).

## Known issues

- **K1** (minor). A test-only way to point the CLI at a fixture transcript. The tests' autouse fixture also removes `CLAUDE_CODE_SESSION_ID` and `CLAUDE_CONFIG_DIR`, so the suite never reads a live transcript (the risk-assessor's R6).
- **K2** (minor). The exact names in `usage` and the SKILL.md table pinned by `test_schema_doc_matches_cli`.
- **K3** (minor). How the CLI finds the session's previous line in both logs cheaply, and what it does when the two logs live in different folders (`main-checkout`).
- **K4** (minor). Where `gather.py` puts the sums: `summary["counts"]` or a top-level key, in both `main()` and `gather_change()`.
- **K5** (minor). Each call parses only transcript lines after the cursor, not the whole file (R12).
- **K6** (minor). Where the Q8 cursor lives and how it is written atomically; timestamp precision against the cursor, with ties broken by `message.id`; whether the API call that runs the CLI falls in its own window; `cost-state` lines are skipped.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | A new optional run-record field `usage`; `tokens` unchanged | Reuse `tokens` with a new shape: two shapes under one name in a log never rewritten | Owner, 2026-12-20 | — | — |
| D2 | Store raw cumulative readings; code derives per-phase figures | Store per-phase deltas: the model computes them and nothing can check them later | Owner, 2026-12-20 | — | — |
| D3 | Readings wait in a sidecar log written by `review-log.py` and committed with the others | Context only: lost at compaction and across sessions | Owner, 2026-12-20 | Adds a third log that every logs-only check must know (AC8), including `configure` (a `RISK.md` High path) | — |
| D4 | Readings at phase ends only | Start and end readings: a fresh session has no `usage` before its first turn ends | default, Medium, A4 | — | — |
| D5 | No reading, and a one-line notice, when `get_session` or its `usage` is missing, or when the CLI refuses a reading | Estimate or write zero: figures that look real but aren't | default, Medium, A5 | The phase writes nothing, and the run's final message says so | — |
| D6 | The CLI refuses a reading that is malformed or lower than the session's earlier maximum | Accept and flag at read time: a typo stays in an append-only log | default, Medium, A6 | Exit 2, nothing written; with Q6 | — |
| D7 | `gather.py` derives differences across the whole logs, deduplicated by identity, ordered by figures then `ts` | Derive within scope only: mislabels first readings | default, Medium, A7 | — | — |
| D8 | `run-record` folds unfolded readings by identity, and skips bad lines with a warning | Fold by time: same-second readings lost or doubled | default, Low, A8 | A bad line is never folded, and the record is still written | — |
| D9 | Cost estimates use only derived differences | Leave model readers as they are: they read cumulative readings as cost | default, Medium, A9 | — | — |
| D10 | `run-record` reads usage from the session transcript itself; the model calls nothing | `get_session` called by the model at each phase end: a step in every phase, cloud only, a turn behind, and figures copied by hand | Owner, 2026-12-22 | Depends on Claude Code's transcript format (AR1) | D2 |
| D11 | No sidecar log; nothing waits between phases | Keep it for hand-offs without a record: brings back the third-log edits, `configure` included | Owner, 2026-12-22 | — | D3, D4, D5, D6, D7, D8 |
| D12 | Split by phase, and list each subagent separately | Phase only: no per-review cost. Tokens on review entries too: changes the review-log shape | Owner, 2026-12-22 | — | — |
| D13 | Tokens only; no `cost_usd` in committed files | Record cost and document it; opt in through config (a High path) | Owner, 2026-12-22 (Q7, option c) | — | — |
| D14 | A record covers the session's messages since its previous run record | Since the item's previous record: wrong when one session runs several items | default, Medium, A10 | — | — |
| D20 | A line covers the session's messages since the session's previous line in either log (R4) | D14's "previous run record": with review entries carrying usage too (D18), the previous line is the boundary | default, Medium, A10 | — | D14 |
| D15 | No transcript, no usage: one warning line, record still written | Fail the record: loses the rest of the record. Write zeros: figures that look real | default, Medium, A11 | — | D5 |
| D16 | `gather.py` sums per item, phase and agent type | Leave reading to models: they would sum by hand | default, Medium, A12 | — | D7, D9 |
| D18 | Usage on every review entry and run record, each covering the session's messages since its previous line; review entries mark phase ends closely enough | Split the run record at phase-skill loads: needs a transcript marker for each way a phase starts, and gives no per-review figure | Owner, 2026-12-22 | Changes the review-log shape too: a second stored shape. Each subagent is still listed separately, as D12 said | D12 |
| D19 | Every message is counted by its own timestamp; a subagent is listed on each line it has messages in | Whole subagents on the line where they start: a background subagent's tail is lost or doubled | default, Medium, A10 | — | — |
| D21 | Repeated windows count once; overlapping windows are reported, not summed | Sum every line: a merged duplicate doubles the figures | default, Medium, A15 | — | — |
| D17 | Only numbers and fixed labels leave the transcript; no subagent description | A capped description: model-written text in a committed log | default, Medium, A13 | — | — |
