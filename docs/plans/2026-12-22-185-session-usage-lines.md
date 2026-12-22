# Session usage on every log line (#185) Design

> **For agentic workers:** load resistance-engine:executing-plans to carry out this design group by group.

**Goal:** `review-log.py append` and `run-record` read the session's token usage from the Claude Code transcript themselves and write it on every line they append. `gather.py` sums it per item, review phase and agent type.

**Spec:** `docs/specs/2026-12-20-185-session-usage.md` (both slices) — decisions applied: D1, D10, D11, D13, D15, D16, D17, D18, D19, D20, D21, D22, D23, D24, D25, D26

**Architecture:** no model

**Open decisions:** none — assumptions: A1–A6

**Size:** 7 tasks in 3 groups, 3 entry paths (`review-log.py append`, `review-log.py run-record`, `gather.py`): one over the rule's two, kept on purpose (Approach, first decision)

**Trust boundary:** unchanged — the transcript is read as data. Only integers, timestamps, model names and agent types leave it, and nothing from it reaches a shell, a query, a template or a prompt.

**Risk:** High — lenses: data-integrity, correctness, privacy, test-integrity, availability-and-cost

**Confidence:** 85% — the reader is plain JSON aggregation; unknowns: a local CLI's layout (spec T7, AR3), resumed sessions (K7, AR8), and whether the assistant message that runs the CLI is already in the transcript when the CLI reads it (A4)

**Alignment:** [APPROVED - READY FOR EXECUTION]

## Approach

A new standard-library module, `skills/recording-runs/scripts/session_usage.py`, owns everything about the transcript. `review-log.py` calls it once per line it writes. That keeps `review-log.py` (763 lines) from growing a second concern, and lets the tests drive the reader directly.

**Finding the transcript (R2).** The session id comes from `CLAUDE_CODE_SESSION_ID`. The projects folder is `$CLAUDE_CONFIG_DIR/projects` when that is set, else `~/.claude/projects`. The transcript is the one `*/<session id>.jsonl` under it, found by name, never derived from the working directory, so worktrees work (AC12). The tests use the same two variables to point the CLI at fixture transcripts, so no test-only path exists in the code (K1).

**Reading messages (R3, R7, R8).** The reader scans the main transcript and every `subagents/agent-*.jsonl` beside it. It keeps an assistant line only when:
- its `sessionId` is the session's;
- it has a `message.id`, a `message.model` and a `timestamp`;
- its `message.usage` has all four of `input_tokens`, `output_tokens`, `cache_read_input_tokens` and `cache_creation_input_tokens` as non-negative integers.

It reads nothing else from the line. Each other line is either not an assistant line, which is ignored (`cost-state`, `user`, `attachment` and so on), or a malformed one, which is skipped and counted. A line with another session's `sessionId` is ignored; an assistant line with none is malformed, since that could be a format change. A model name or agent type must be 1 to 100 printable characters. A line half-written when the CLI reads it warns once and is counted by the next call. A message seen on several lines, or in several files (a fork's copy), is one message. Its time is its earliest timestamp anywhere, and it belongs to the file where that earliest line is: the main thread, or the subagent named by that file's `meta.json` `agentType` (`unknown` when the file is missing or unreadable).

**What a line counts (R4, D20, D23, D25, D26).** A line counts every recognised message whose id the cursor doesn't hold. The cursor file is `<session folder>/resistance-engine-usage.json`, where the session folder is `<session id>/` beside the transcript, created when missing. It holds:
- `counted`: the ids of every message counted so far, those the fallback treated as counted included;
- `skipped`: a hash of each malformed line already reported, so an old one doesn't warn again or hide a true zero;
- `through`: the latest message time counted so far;
- `ts`: the later of its previous value and the `ts` of the line that wrote it, since two calls can append out of `ts` order;
- `lines`: the hashes of every line with that `ts`, since an entry and a record can be written in the same second.

The line's `from` is the previous `through`, and its new `through` is the later of that and the latest message counted, so windows meet end to end.

The cursor is trusted when it has that shape and the session's newest line in the log folder's two logs has no later `usage.through`, no later `ts`, and, when the `ts` is equal, a hash the cursor holds. Otherwise every message at or before the latest `through` known, from the session's lines and any readable cursor, counts as counted too, and `from` is that `through` (AR10). It is the latest one, not the newest line's, because lines can be appended out of `ts` order. With no such line either, the window starts at the session's start (`from: null`).

`review-log.py` takes a lock on a file in the session folder, reads the cursor, appends the line, writes the cursor through a temporary file and `os.replace`, and releases the lock. It waits at most two seconds for the lock (A6), then goes on without it. A line without `usage` never uses up messages (AC17). It writes the cursor only to note the malformed lines it warned about, so they are warned about once. `append_line` stays outside the catch-all around the reader and the cursor: a failed append still fails the command.

**The shape** (K2). This is a stored format, so it is the contract:

**Contract:** the `usage` object on a review entry and on a run record; field names are permanent once released.

```json
{"session": "<first 12 hex of sha256(session id)>", "from": "<timestamp or null>", "through": "<timestamp>",
 "main": {"<model>": {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}},
 "subagents": [{"agent_type": "<agentType>", "models": {"<model>": {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}}}]}
```

`subagents` holds one entry per subagent transcript with messages in the window, sorted by agent type and then by first message time, so the line is deterministic. Agent ids aren't stored (R7). An empty window has `from` and `through` both equal to the previous end, `main: {}` and `subagents: []`. It is written only when the transcript has at least one recognised message and no malformed assistant line that hasn't been reported follows the last counted message in any file (R4). Otherwise the line has no `usage` and the CLI warns (R8, AC18, AC22).

**When `usage` is left out (R8, D22).**
- No `CLAUDE_CODE_SESSION_ID`: silent.
- A session id with no transcript, or with no recognised message: one warning line naming the reason.
- Nothing new counted, but new malformed assistant lines: one warning line (AC22).

When some new messages are readable and others malformed, `usage` is written from the good ones, and the warning gives the count of the rest.

The warning goes to stderr. It never changes the exit code, so `append` and `run-record` keep exit codes 0 and 2 as today.

**Refusing a caller's `usage` (R2, AC5).** `usage` joins `OPTIONAL_RUN_RECORD_FIELDS`, so the field table test stays true. `validate_run_record` refuses it in the input with its own message, because only the CLI writes it. `append` gets no flag for it.

**One plan for three entry paths** (Medium, *applied unless you object*). The sizing rule allows two entry paths per plan. Slice 2 is one reader, `gather.py`, plus two lines of standards text. Splitting it off would mean sharding an approved spec for two tasks, and slice 2 can't be checked before slice 1 writes the shape it reads. Group G3 keeps it apart, with its own checkpoint.

**`gather.py` (R9, R10).** A new `usage` key sits next to `counts` in both `main()` and `gather_change()`:
- the duplicate and overlap set is computed over every line of both logs, whatever the scope;
- the sums cover the lines in scope;
- the sums are per item, per review phase (main thread and per agent type), and the records' remainder;
- it also lists the overlapping lines, and counts the lines with no `usage`.

Two lines are duplicates when they are identical in full (D25). They overlap when their windows share more than an endpoint, or when one is a single point strictly inside the other. The line whose window starts earlier counts.

Rejected alternatives:
- Storing byte offsets in the cursor so the CLI skips the scanned part: offsets break when a subagent file is added or a fork copies a line. A full scan of a 2.5 MB transcript takes well under a second.
- Counting a window up to "now" instead of the latest message: R4 fixes the end as the last message counted.

**Deliberate deferrals:**
- **A full transcript scan on every call** (K5). The MVP reads every line and filters by id. It's cheap to change later because the scan is one function. Revisit when a call takes over a second (`## Measuring impact`).
- **Resumed and `--fork-session` layouts** (K7). The MVP filters by `sessionId` only (R3) and accepts AR8. Revisit when a resumed session's line shows a total larger than its own visible work.

## Known issues

- **K1:** fixed by Tasks 1 and 2. `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_SESSION_ID` are the test hook, and `tests/conftest.py` clears both for the whole suite.
- **K2:** fixed by the contract above and Task 5's field tables.
- **K3:** fixed by Task 3. The fallback reads the log folder's two logs for the session hash. Under `main-checkout` that folder is the main checkout's, the same one the line is written to.
- **K4:** fixed by Task 6: a top-level `usage` key in both `main()` and `gather_change()`.
- **K5:** kept as a deliberate deferral (above).
- **K6:** fixed by Task 3. The cursor is written atomically. Times are compared as parsed UTC datetimes, not strings, and ids decide what is counted. `cost-state` lines are ignored as non-assistant lines (Task 2). The call that runs the CLI is counted if its line is already written (A4), and is otherwise counted on the next line.
- **K7:** kept as a deliberate deferral (above), with AR8.

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | A message's id is unique within a session | Low | Spec T1 and T9: an id repeats only across one message's lines and a fork's copies | Task 2's dedupe would merge two messages |
| A2 | The session hash is the first 12 hex digits of SHA-256 of the session id: enough to match lines, not reversible in practice | Medium | D24 | The stored `session` values can't be changed after release; a longer hash later would need readers to match both lengths |
| A3 | With `--log PATH` the line still carries `usage` and moves the cursor, like any other line | Medium | The flag only chooses the file; the spec draws no distinction | A scratch `--log` write in a real session takes its window with it (like AR9), and if its cursor write fails, the next line counts that window again, since the fallback doesn't read the `--log` file (R12). Task 4 would skip usage under `--log` instead |
| A4 | The assistant message whose tool call runs the CLI may or may not be in the transcript when the CLI reads it; either way it is counted once, on this line or the next | Low | Each message is counted once, by id | — |
| A5 | A subagent transcript's lines carry the parent's `sessionId` | Low | Spec T9 and T10 | Task 2's filter would drop subagents; AC1's test catches it |
| A6 | Two seconds is long enough to wait for the lock | Low | The locked section is one file scan and two small writes | Change the constant; a call that gives up can leave an overlap, which R9 reports |

## Must not change

| Row | Test | State |
|---|---|---|
| MNC1 | `tests/scripts/test_review_log_cli.py`: the SKILL.md example record, with no session id in the environment, is written as the input plus `ts`, with and without `--log` | add in Task 1, passes on today's code |
| MNC6 | `tests/scripts/test_retrospective_gather.py`: on logs with no `usage`, the output without its `usage` key equals today's golden output | add in Task 6 before the change; the comparison excludes only the new key |
| MNC2 | `tests/scripts/test_run_records.py`: a missing `tokens` exits 2 (existing), and `tokens: {"planning": "x"}` exits 2 | the second is added in Task 1 and passes on today's code |
| MNC3 | Existing `append --tokens` test in `tests/scripts/test_review_log_cli.py` | existing; must stay green |
| MNC4 | Existing `tests/scripts/test_log_commit_scope.py` and `test_log_commit_union.py` | existing; must stay green (no new file in the checkout) |
| MNC5 | `tests/scripts/test_review_log_cli.py`: an `append` with no session id gives exactly today's keys | add in Task 1, passes on today's code |

## Callers and blast radius

`build_entry` and `validate_run_record` keep their signatures. The usage is attached in `main()` after validation, so their direct callers in the tests are unaffected. Every test that runs the CLI as a subprocess inherits the environment. Task 1's suite-wide fixture removes the two variables, so those tests see no `usage` and keep passing unchanged. These read the logs and tolerate an extra field (spec grounding):
- `gather.py`;
- `candidates.py`;
- `pr-gate-check.py`;
- `changes.py`.

Nothing else imports `review-log.py`. `running-retro-of-retros/scripts/window.py:134` calls `gather_change()` and reads only `counts` and `items`, so the new key doesn't reach it.

## Risk register

Risk: High. Lenses: data-integrity, correctness, privacy, test-integrity, availability-and-cost. From the `risk-assessor`, 2026-12-22: R1–R18 on e71c56a, R19–R25 on the amendment (9bdaff3).

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A line reaches its file after its timestamp (up to 52.6 s here). A subagent message under way when the main thread logs is older than the new cursor, so no line ever counts it | data-integrity | 3 × 3 | High (floor) | Decided: D25 and D26, counting by message id. Task 3 (AC19, AC20). The fallback's loss is AR10, for sign-off |
| R2 | An unexpected reader error stops the entry or record from being written | data-integrity | 3 × 2 | High (floor) | Task 4: a reader error warns and leaves `usage` out; a failed cursor write warns and keeps the line as written |
| R3 | The session folder may not exist, so every cursor write fails | data-integrity | 3 × 2 | High (floor) | Task 3 creates it |
| R4 | Two calls at once read the same cursor | data-integrity | 3 × 2 | High (floor) | Task 4 holds a lock from cursor read to cursor write, waiting a bounded time (R25) |
| R5 | A wider-scoped fixture would run the CLI against the live session and move its cursor | test-integrity | 3 × 1 | High (impact 3) | Task 1 clears the variables before collection |
| R6 | The MNC6 pin could be edited to follow the code | test-integrity | 2 × 2 | Medium | Task 6: golden output from today's `gather.py` |
| R7 | `--change` reads only the change's lines, so it misses an overlap with the base | correctness | 2 × 2 | Medium | Task 6 reads both logs at the change's head |
| R8 | Overlap ties are undefined | correctness | 2 × 2 | Medium | Task 6's tie order |
| R9 | `gather.py` trusts a damaged `usage` | data-integrity | 2 × 2 | Medium | Task 6 validates it |
| R10 | Every call scans the whole transcript | availability | 2 × 2 | Medium | Applied: K5's trigger. Skipping lines before parsing would hide unreadable ones (AC7) |
| R11 | `gather.py` prints every line's `usage` to a model | availability | 2 × 2 | Medium | Task 6 strips it from the printed rows |
| R12 | A `--log` line whose cursor write fails is counted again | correctness | 2 × 2 | Medium | A3 |
| R13 | Labels are copied unchecked | privacy | 3 × 1 | High by the impact rule; the labels are owner-accepted (D24) | Task 2 bounds them |
| R14 | A boolean passes as a count | correctness | 1 × 2 | Low | Task 2 |
| R15 | Two transcripts have the session's name | correctness | 2 × 1 | Low | Task 2 warns and leaves `usage` out |
| R16 | A `<synthetic>` message counts as recognised | correctness | 1 × 2 | Low | Task 2 ignores it |
| R17 | The review-entry table isn't pinned | test-integrity | 1 × 2 | Low | Task 5 |
| R18 | Python before 3.11 can't parse a trailing `Z` | correctness | 1 × 2 | Low | Task 2 |
| R19 | A fork's copy with its parent's timestamp is counted twice | correctness | 3 × 2 | High (floor) | D26; Tasks 2 and 3 (AC21) |
| R20 | A late-only line whose cursor write failed leaves `through` unchanged, so the cursor looks current | data-integrity | 3 × 2 | High (floor) | Task 3 compares `ts`, and the line's hash when the `ts` is equal |
| R21 | A format change in mid-session reads as a true zero | correctness | 3 × 2 | High (floor) | Task 3 (AC22) |
| R22 | A single-point window sits inside a larger one | correctness | 2 × 2 | Medium | Task 6 (R9 in the spec) |
| R23 | An overlapping line left out takes its late messages with it | correctness | 2 × 2 | Medium | AR10; `gather.py` lists the line |
| R24 | A cursor with valid JSON but the wrong shape turns `usage` off for good | data-integrity | 3 × 2 | High (floor) | Task 3 treats it as damaged and rewrites it |
| R25 | A stuck lock, or a swallowed append error, costs the log line | data-integrity | 3 × 2 | High (floor) | Task 4 |

## Measuring impact

- **Outcome signal:** run records and review entries written in cloud sessions after release carry `usage`, and #63's E11 sums them per session. Their totals agree with `get_session` within the spec's AR6 margins.
- **Revisit triggers:**
  - K5: a `review-log.py` call taking over a second on a long session.
  - K7: a resumed session's line showing more tokens than its own work.
  - A3: a scratch `--log` write found to have taken a real window.

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–3 | the test isolation (suite-wide) and the new `session_usage.py` reader and cursor | yes |
| G2 | 4–5 | wiring into `review-log.py`, and the `recording-runs` docs | yes |
| G3 | 6–7 | `gather.py`'s sums and the two cost standards that read them | yes |

### Task 1: The test suite never reads a live transcript, and today's line shapes are pinned

**Covers:** MNC1, MNC2, MNC5 (preconditions for every later task)
**Files:** `tests/conftest.py`, `tests/scripts/test_review_log_cli.py`, `tests/scripts/test_run_records.py`
**Callers:** none
**Decisions:** K1
**Tests:**
- `tests/conftest.py` removes both variables when it is imported, before collection, so no fixture scope sees them (R5).
- An autouse fixture there also removes `CLAUDE_CODE_SESSION_ID` and `CLAUDE_CONFIG_DIR` for every test.
- A test asserts the fixture works by checking both variables are absent inside a test.
- The MNC1, MNC2 and MNC5 tests above, which pass on today's code before any other change.

### Task 2: The reader counts a session's messages once, by model and by subagent, and copies nothing else

**Covers:** AC2, AC6, AC7, AC11, AC12, AC18; part of AC1 and AC10 (the counting)
**Files:** `skills/recording-runs/scripts/session_usage.py`, `tests/scripts/test_session_usage.py`
**Callers:** none yet (Task 4 calls it)
**Decisions:** D10, D13, D17, D19, D24, A2, A5
**Tests:** these build fixture transcripts in `tmp_path` under a fake `CLAUDE_CONFIG_DIR`:
- A message split over three lines is counted once (AC2).
- A fork that copies a parent message counts it once, on the main thread (AC11).
- A message with another `sessionId` isn't counted.
- A line that isn't JSON, and an assistant line missing `cache_creation_input_tokens` or with a string count, are skipped and counted. A transcript with no recognised message gives no usage, not zeros (AC7, AC18).
- A marker string placed in message text, tool input, a `meta.json` `description` and a `cost-state` line appears nowhere in the result, and the result's keys are exactly the contract's (AC6).
- The transcript is found from a working directory that differs from its slug (AC12).
- A missing `meta.json`, or an `agentType` that isn't a string of at most 100 characters, gives agent type `unknown` (R13).
- A boolean count or a model that isn't such a string makes the message malformed (R13, R14). A `<synthetic>` message is ignored (R16).
- Two transcripts with the session's name give no usage and a warning (R15).
- A timestamp ending in `Z` parses without relying on Python 3.11 (R18).
- An equal-timestamp copy belongs to the main thread (AC21).
- A subagent's tokens go under its `agentType`, per `message.model`, not the `meta.json` model alias.

### Task 3: A line counts what no earlier line of the session counted, wherever that line was written

**Covers:** AC3, AC15, AC17, AC19, AC20, AC21, AC22; the windowing half of AC10
**Files:** `skills/recording-runs/scripts/session_usage.py`, `tests/scripts/test_session_usage.py`
**Callers:** none yet
**Decisions:** D20, D23, D25, D26, A1, A4
**After:** Task 2
**Tests:**
- With a cursor, only messages whose id it doesn't hold count, and `from` is its `through` (AC3).
- After a first call, a subagent file gains a message stamped before `through`: the next call counts it once, and the call after that doesn't (AC19).
- A cursor behind the session's newest log line, by `through` or by `ts`, isn't trusted alone: messages up to that line's `through` count as counted (AC20, R20).
- A fork file that appears after its parent's message was counted, with a copy at the same timestamp, adds nothing. Neither does a copy that is on disk before its parent's line and was counted then (AC21, R19).
- Readable counted messages followed only by malformed assistant lines give no `usage` and a warning (AC22, R21).
- A line that counts only a late message has `from == through` and its tokens.
- With no cursor but a log line for the session hash, the window starts at that line's `through`. With neither, `from` is null.
- A window with no new messages gives `from == through ==` the previous end and empty `main` and `subagents` (AC15).
- The cursor isn't moved when the caller reports that the line was written without `usage`, so the next window covers the gap (AC17).
- A background subagent's messages from before and after the first line are on the two lines, with none on both (AC10).
- After a fallback call, a second call with the repaired cursor counts none of the old messages (AC20).
- A failed cursor write is noticed when the next line falls in the same second (R20).
- Two lines appended out of `ts` order leave the cursor trusted.
- A malformed line already reported doesn't warn again, and a later line with nothing new is a true zero.
- A cursor file that isn't JSON, is `[]`, or has a bad time falls back to the logs with a warning, and the next write repairs it (R24).
- The cursor write goes through a temporary file in the same folder and a rename. A session with no folder yet gets one (R3).

### Task 4: `append` and `run-record` write `usage` on every line, and refuse it from the caller

**Covers:** AC1, AC4, AC5, AC8, MNC2, MNC3, MNC4 (MNC1–MNC5 stay green)
**Files:** `skills/recording-runs/scripts/review-log.py`, `skills/recording-runs/SKILL.md` (the run-record table's `usage` row only: `test_schema_doc_matches_cli` ties it to the CLI's field list), `tests/scripts/test_review_log_cli.py`
**Callers:** none of the signatures change; the usage is attached in `main()`
**Decisions:** D1, D15, D18, D22, A3
**After:** Task 3
**Tests:** these run through the CLI as a subprocess with a fixture transcript:
- An `INDEPENDENT_AUDIT` entry after an auditor subagent carries the main thread's tokens and one `resistance-engine:auditor` subagent (AC1).
- A run record after that entry carries only what came after it. A run with no entry carries the whole run (AC8).
- With no session id the line has no `usage` and stderr is empty. With a session id and no transcript, the line has no `usage` and stderr has one line (AC4).
- A run-record input with `usage` exits 2 and writes nothing (AC5).
- The exit code is 0 whatever the reader reports.
- The cursor moves after a line with `usage` and not after one without.
- An `agent-x.jsonl` that is a directory and a reader forced to raise an unexpected exception each leave the line written with one warning (R2). With a regular file at the session folder's path, the line keeps its `usage` and warns twice: the cursor can't be read, and can't be saved (R4, AR10).
- A lock held by another process delays the line by the bounded wait and no more, and a failing append still exits non-zero (R25).
- Two calls started together share no message, whatever order they append in. Where no lock is available, the call goes on without one (R4).

### Task 5: The recording-runs docs describe `usage` as written, and say what it isn't

**Covers:** none directly. It documents R1, R5 and AR6, and `test_schema_doc_matches_cli` (with `usage` now in `OPTIONAL_RUN_RECORD_FIELDS`) proves the table matches.
**Files:** `skills/recording-runs/SKILL.md`, `skills/recording-runs/scripts/review-log.py` (module docstring), `tests/scripts/test_review_log_cli.py`
**Callers:** none
**Decisions:** D18, R5, AR6
**After:** Task 4
**Tests:** `test_schema_doc_matches_cli` still passes, and a new assertion finds a `usage` row in the review-entry table (R17). `check-skill.py skills/recording-runs` passes. The text says:
- the CLI writes `usage` itself, from the transcript;
- a run record's `usage` is the remainder after the run's last review entry, so a run's cost is its lines in both logs;
- the figures are a lower bound;
- `usage` is absent, never zero, when the transcript can't be read.

### Task 6: `gather.py` sums usage per item, review phase and agent type, once per window

**Covers:** AC9, AC13, AC14, AC23, AC24, MNC6
**Files:** `skills/running-retrospectives/scripts/gather.py`, `skills/running-retrospectives/SKILL.md` (line 47's account of the output: the `usage` key, and rows without it), `tests/scripts/test_retrospective_gather.py`
**Callers:** none of `summarise`'s callers change; the new key is built beside it in `main()` and `gather_change()`
**Decisions:** D16, D21, D25
**After:** Task 4
**Tests:**
- The MNC6 pin, written first: golden output captured from today's `gather.py` and committed as a fixture, compared with the new output minus its `usage` key. The no-usage count is a separate assertion (R6).
- Under `--change`, a change's line that overlaps a line already on the base is left out and listed (R7).
- Ties: `from: null` sorts first; for equal starts the later `through` counts, then the earlier `ts`, then the line's position (R8).
- A `usage` that isn't an object, or has a bad count or no `through`, is tallied as malformed and never summed (R9).
- The printed `runs` and `reviews` rows carry no `usage` (R11).
- AC9's fixture: item X has a `SPEC_REVIEW` entry with a `fork` subagent, a `CHECKPOINT_REVIEW` entry with a reviewer, a record with `usage` and one without. The output shows X's total across both logs, each phase's main thread apart from its subagents by agent type, the fork as its own figure, the records' remainder, and one line with no usage.
- The same line twice is counted once (AC13). An empty line and a late-message line with the same single-point window both count (AC23).
- Two overlapping windows under different items: the later-starting one is left out of its item's total and listed. The other item's total is unchanged, also under `--item` for either item (AC14).
- Two windows that share only an endpoint both count. A single-point window strictly inside another overlaps it, and one at either end doesn't (AC24, R22). Identical lines are compared as raw text, before `gather.py` normalises them.

### Task 7: The two cost standards fit cost from `gather.py`'s per-item sums

**Covers:** AC16
**Files:** `skills/planning-features/references/standards.md`, `skills/specifying-features/references/standards.md`, `tests/scripts/test_session_usage_contract.py`
**Callers:** none
**Decisions:** R5, R10
**After:** Task 6
**Tests:** a contract test asserts that each file's cost line names `gather.py` and both logs' `usage`, and no longer tells the model to fit cost from `.run_records.jsonl` alone. `check-skill.py` passes on both skills.

## Change list

- **G1** (2026-12-22, from the executor's deviations, judged right by the checkpoint reviewer): the cursor's `lines` field; a line without `usage` notes its reported malformed lines; the fallback's `from` is the latest `through` known; lines with no `sessionId` are malformed, and labels must be printable.
- **G2** (2026-12-22, checkpoint finding): a session folder that can't be made costs the cursor, not the `usage`. An unexpected error's warning names only its type, since its text could quote the transcript.
- **G3** (2026-12-22, checkpoint findings and deviations judged right):
  - The cost standards run `gather.py --all` once, since `--item` for each item prints far more, and use only items with no `no_usage` or `malformed` line and with tokens.
  - A line left out as an overlap doesn't push out another. That loses the fewest tokens and counts none twice; R9 leaves it open.
  - On the last tie, review entries come before run records, and an unreadable `ts` sorts last.
  - `gather.py` also reports `duplicates`, and `no_usage` and `malformed` per item. Its counts cover the lines in scope, while duplicates and overlaps are looked for in both whole logs.
