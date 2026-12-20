# #185: Record each session's real usage in run records

**Status:** Draft, under review. Q1–Q3 answered (D1–D3); waiting for the reviews, then the owner's `[SPEC-APPROVED]`.
**Triage:** Work item. Risk: High (floor: changes the stored shape of `.run_records.jsonl`, an append-only log that is never rewritten). Lenses: data-integrity, correctness, ai-and-model. Starts at: specifying-work-items.
**Shards:** one document. #185 names no feature, the repo has no architecture model, and the change is one behaviour (record usage) across one schema, one script and the skills that call it.
**Issue:** #185 (discovered from #63, whose E11 measurement consumes this shape).

## Problem

Run records can't say what an item cost. `tokens` is `{}` in every new-engine record, because a session doesn't know its own usage (#185). The owner asked on 2026-12-20 whether #107 S2 cost more than the item before it, and the answer had to be pieced together from the session API by hand. #63 is about to move to a fresh session per phase to cut cost, and its E11 case needs per-phase figures to show whether that works.

The figures exist: in a cloud session, `get_session` returns the session's cumulative `usage` (F1–F3 below). This item records them as they are returned, at each phase end, and carries them into the run record. It never estimates.

## Slices

1. **Readings and the record** (AC1–AC6, AC8): `review-log.py usage` writes a validated reading to a sidecar log. `run-record` folds the item's new readings into the record. The four phase skills take a reading at each phase end. The logs-only checks (commit, PR gate, `changes.py`, `ship`, `configure`) treat the sidecar as a log. This slice is shippable alone, and #63 can consume it.
2. **Per-phase figures** (AC7): `gather.py` derives each reading's difference from the previous reading of the same session, so a retrospective can compare items and phases by cost.

## Behaviour rules

- **R1 (D1).** Usage goes in a new optional run-record field `usage`. `tokens` and the review entry's `--tokens` keep their shape and meaning.
- **R2 (D2).** A reading is `get_session`'s `external_metadata.usage` copied as returned (`input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `cost_usd`), with the calling session's id, the item, the phase that ended, and the time the CLI wrote it. No reading holds a computed figure, and the model never subtracts.
- **R3 (D3).** A reading is written only by `review-log.py usage`, to a sidecar log in the log folder. It is append-only, kept by the same folder rule and `committed`/`main-checkout` setting as the other two logs, and committed with them by `review-log.py commit`, with a union merge like theirs.
- **R4 (A4).** A phase (`explore`, `design`, `build`, `ship`) takes one reading when it ends: when it hands off to another phase, and when the run stops in it, before the run record. `ship` takes its reading just before writing the record. A reading reflects the session as of its last completed turn (F3).
- **R5 (A8).** `run-record` folds into the record, as `usage.readings`, every reading of the record's item logged after that item's last run record, in log order. This is the same "only this run's" rule that reviews follow. With no such reading, the record has no `usage` field. A caller-supplied `usage` field is refused: only the CLI writes it.
- **R6 (A5).** When the `get_session` tool isn't available, or it returns no `usage`, the phase writes no reading and says so in one line of its final message. Nothing is estimated, and nothing is written as zero.
- **R7 (A6).** The CLI refuses (exit 2, nothing written) a reading with:
  - a count that isn't a non-negative integer, or a `cost_usd` that isn't a non-negative number;
  - a phase outside the four;
  - a session id that isn't `session_` followed by letters and digits;
  - any figure lower than the same session's previous reading in the sidecar. Cumulative figures never fall, so a lower one is a transcription error.
- **R8 (A7).** `gather.py` reports, for each reading of a record it reads, the difference from the previous reading of the same session across the records it reads. A session's first reading is reported as cumulative from the session's start and marked so. `gather.py` judges nothing: comparing items and phases is the retrospective's work.

## Capability grounding

- `review-log.py` has the subcommands `append`, `run-record` and `commit` (`review-log.py:545-569`). `LOG_NAMES` (`:49`) maps subcommands to the two logs and drives `commit_logs`, `commit_guard` and `union_lines`. `validate_run_record` (`:459`) refuses unknown fields and requires `tokens` as `{str: int}` (`:484`).
- `commit` stages only the logs that exist, plus `.gitattributes` when it adds a `merge=union` line (`:673-730`). It never pushes.
- `pr-gate-check.py` finds "the branch's last real commit" by excluding the two logs and `.gitattributes` (`:51-52`, `:127-131`). A commit that touches a third file would count as real and hide an earlier `CODE_REVIEW`. So the sidecar must join `LOGS` there.
- Other places that name only two logs:
  - `changes.py:45` (`marker_only`);
  - `ship` SKILL.md's uncommitted-files check (`:143`, `:146`);
  - `configure` SKILL.md `:24` (a High path in `RISK.md`).
- `gather.py` and `candidates.py` read run records with `.get` and tolerate extra fields. No reader uses `tokens`.
- Every phase writes its run record "when the run stops in this phase" (explore `:26`, design `:32`, build `:45`) or in `ship` Step 1b (`:44-78`).
- `test_review_log_cli.py::test_schema_doc_matches_cli` pins the SKILL.md field table to the CLI's field lists.

## Assumptions surface

### What was measured (2026-12-20, this cloud session; evidence on #185)

| id | Fact | Status | Evidence |
|---|---|---|---|
| F1 | `get_session` with `session_id` omitted returns `external_metadata.usage` = `{input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, cost_usd}`, cumulative for the session | VERIFIED | Readings U1/U2 in the #185 comment of 2026-12-20 |
| F2 | `usage` includes subagents dispatched with the Agent tool | VERIFIED | Output rose 8,685 over a turn whose main thread wrote a few hundred tokens and whose one subagent wrote ~4k |
| F3 | `usage` (and `context_usage`) update only at turn end: a reading reflects the session as of its last completed turn | VERIFIED | Absent and `used_tokens: 0` throughout turn 1, before and after an 82k-token subagent; present at turn 2's start |
| F4 | Local CLI and bridge sessions report no `usage` | UNVERIFIED | Only cloud sessions are visible from here; the issue's note says the bridge sessions checked had none. The design treats any missing `usage` the same way, so this doesn't block |
| F5 | Readers of `.run_records.jsonl` (`gather.py`, retro scripts) tolerate an unknown optional field | VERIFIED | `gather.py` reads fields with `.get`; only `review-log.py` validates, on write |

### Assumption log

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | Usage goes in a **new optional field `usage`**; `tokens` keeps its shape and meaning (subagent counts per phase, often `{}`) | VERIFIED (decided: D1) | High: Q1 | `tokens` is `{phase: int}` and required on every record since 0.9.3; reusing it with a new shape makes old and new records ambiguous to every reader | Records with the field can't be rewritten; a later version can stop writing it |
| A2 | The record stores **raw cumulative readings**, not deltas: each reading is `get_session`'s numbers as returned, with the `session_id` and the phase boundary it was taken at. Per-phase figures are derived by code (the retrospective's `gather.py`) as the difference between consecutive readings of the same session, never by the model | VERIFIED (decided: D2) | High: Q2 | A model doing subtraction over 9-digit numbers is a correctness risk, and a stored delta can't be checked against its source afterwards | As A1 |
| A3 | Readings persist between the phase start and the run record in a **sidecar log written only by `review-log.py`** (a new `usage` subcommand), keyed by item and session, and `run-record` folds the item's readings into the record. Under `committed` the sidecar is committed with the other two logs, so a reading from one session reaches a run record written in a later one (#63's session-per-phase) | VERIFIED (decided: D3) | High: Q3 | A reading held only in context is lost at compaction, and a phase that hands off writes no record | A new file in the log folder; can be dropped by a later version |
| A4 | One reading at each phase **end** only (R4), not at its start too. The first draft proposed start and end readings; at a fresh session's first turn `usage` doesn't exist yet (F3), so a start reading would be missing or zero. Consecutive end readings tile the session with no gap or double count. The turn that takes a reading is counted in the next phase, and a session's last turn after its last reading isn't counted at all | VERIFIED (F3) | Medium, *applied unless you object* | F3 | Add start readings in the phase skills; the sidecar shape allows it |
| A5 | When `get_session` is absent or returns no `usage`, nothing is recorded: the field is left out, never zero or estimated, and the phase's final message says usage wasn't available | VERIFIED (issue acceptance) | Medium, *applied unless you object* | Issue acceptance; F4 | Revert R6 in the phase skills |
| A6 | `review-log.py` validates each reading: the five counts are non-negative integers (`cost_usd` a non-negative number), `session_id` matches `session_[A-Za-z0-9]+`, the phase is one of the four, and within a session the counts never fall | UNVERIFIED | Low | `count()` and `one_of()` already exist in `review-log.py` | revert |
| A8 | `run-record` folds the readings logged since the item's last run record (R5), the rule reviews already follow | VERIFIED | Low | SKILL.md "Only this run's reviews" | revert |
| A7 | `running-retrospectives` gets per-phase and per-item cost from the readings (the issue's last scope bullet). It is part of this item only as far as `gather.py` exposing the derived deltas; any judgement on them stays with the retrospective | UNVERIFIED | Medium, *applied unless you object* | Issue scope | revert |

### Questions put to the owner (answered: D1–D3)

**Q1 — New field, or reuse `tokens`?** Recommended: a new optional `usage` field (A1). `tokens` stays as it is. Reusing it would mean a second shape under the same name in a log that is never rewritten.

**Q2 — Raw readings or deltas in the record?** Recommended: raw cumulative readings, with code deriving per-phase figures (A2). The alternative, a per-phase delta object `{phase: {input, output, cache_read, cache_write, cost_usd, session_id}}`, is closer to the issue's sketch and easier to read by eye, but the model computes it and nothing can check it afterwards.

**Q3 — Where readings wait until the record is written?** Recommended: a sidecar log written by `review-log.py` and committed with the others (A3). It is a new stored file. The alternative is keeping readings in context until the record, with no new file. That works only when a whole run is one session with no compaction, which #63 is moving away from.

Record shape (illustrative; the design document fixes the exact names):

```json
"usage": {"readings": [
  {"session_id": "session_01…", "phase": "design", "input": 21, "output": 4153,
   "cache_read": 812984, "cache_write": 117391, "cost_usd": 0.94, "ts": "2026-12-20T19:12:42Z"},
  {"session_id": "session_01…", "phase": "build", "input": 578, "output": 12838,
   "cache_read": 1636788, "cache_write": 142257, "cost_usd": 1.44, "ts": "2026-12-20T19:16:24Z"}
]}
```

## Risk

Risk: High (floor: a new stored shape in an append-only log, and a new stored file). Lenses: data-integrity, correctness, ai-and-model.

**Who could be harmed, and how.**
- The owner and any plugin user would act on wrong cost figures. A figure that is estimated, zero, mistyped or charged to the wrong phase would steer process decisions such as #63's session-per-phase.
- A plugin user whose logs are committed to a public repository would publish per-item spend (`cost_usd`) and session ids. Session ids already appear in commit trailers in this repo. Spend is new.
- Any branch could hit a logs-only check that doesn't know the sidecar. The PR gate would warn falsely, and `configure` or `ship` would stop on "uncommitted work".

**Must never happen.**
- A reading or a `usage` field that wasn't copied from `get_session` (R2, R5, R6; AC3, AC5, AC6).
- A record valid today being refused (MNC1, MNC2).
- A log-only commit hiding a `CODE_REVIEW` from the PR gate (AC8, MNC4).
- A reading lost between a phase end and the record, at compaction or across a session hand-off (R3, AC2).

**Accepted risks** (proposed for sign-off with `[SPEC-APPROVED]`):
- **AR1.** A session's last turn after its last reading isn't counted (F3). The error is one turn per session, and #63 can read a finished session's exact total with `get_session(session_id)`.
- **AR2.** The model copies the figures into the CLI by hand. R7's never-falls check catches a figure typed too low, but not one typed too high.
- **AR3.** `cost_usd` is committed with the logs, so a public repository publishes it. A user who doesn't want that sets `run_logs: main-checkout`.

## Acceptance criteria

- **AC1.** Given a cloud session whose `get_session` returns `usage`, when a phase ends, then the sidecar gains one reading with the item, session id, phase, the five figures exactly as returned, and a `ts`.
- **AC2.** Given readings for item X logged after X's last run record, some written in an earlier session on the same branch, when `run-record` writes X's record, then `usage.readings` holds exactly those readings in log order.
- **AC3.** Given no reading for X since its last run record, when `run-record` writes X's record, then the record has no `usage` field.
- **AC4.** Given a reading that breaks any check in R7, when `review-log.py usage` runs, then it exits 2 with a message naming the field, and the sidecar is unchanged.
- **AC5.** Given a run-record input that contains `usage`, when `run-record` runs, then it exits 2 and writes nothing.
- **AC6.** Given a session where `get_session` is unavailable or returns no `usage`, when a phase ends, then no reading is written and the final message says usage wasn't available.
- **AC7.** Given records whose readings for session S have outputs 4,153 then 12,838, when `gather.py` reads them, then it reports the first as cumulative from S's start (4,153, marked so) and the second as 8,685. Every other figure is handled the same way.
- **AC8.** Given a commit by `review-log.py commit` that touches only the logs, the sidecar and `.gitattributes`, when the logs-only checks look at it, then each treats it as log-only. The PR gate still finds the earlier `CODE_REVIEW` for HEAD. `changes.py` counts the commit as log-only. `.gitattributes` has a `merge=union` line for the sidecar. Neither `ship` nor `configure` stops on the sidecar.

## Must not change

- **MNC1.** Given the SKILL.md example record (`{"item_id": "fix-title-message", "skill": "build", …, "tokens": {}, "friction": []}`), when `run-record` runs with no readings logged, then the line it writes is the input plus `ts`, as today.
- **MNC2.** Given a record without `tokens`, or with `tokens: {"planning": "x"}`, when `run-record` runs, then it exits 2, as today.
- **MNC3.** Given `append --tokens 85000`, when the entry is written, then it holds `"tokens": 85000`, as today.
- **MNC4.** Given a branch whose last commit touches only `.review_log.jsonl` and `.run_records.jsonl` after an approved `CODE_REVIEW`, when the PR gate runs, then it gives no "no `CODE_REVIEW`" warning, as today.
- **MNC5.** Given a repository where no reading was ever written, when `commit` runs after an append and a run record, then `.gitattributes` gains exactly the two union lines it gains today, and no sidecar file is created.

## Non-goals

- Estimating usage, or recording any figure when `get_session` gives none. Local CLI and bridge sessions record nothing (F4).
- Per-subagent or per-tool breakdowns: the session total includes subagents (F2), and that is the figure.
- Changing `tokens`, the review entry's `--tokens`, or `executing-plans`' per-group tallies.
- Readings in runs that start outside the four phases (`debugging`, retrospectives, skills run directly). Their records simply carry any readings the item has.
- Judging cost in retrospectives (proposals, thresholds). `gather.py` only exposes the figures (R8).
- #63's E11 measurement and its handover rules, which #63 owns.
- Rewriting existing records.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | A new optional run-record field `usage`; `tokens` unchanged | Reuse `tokens` with a new shape: two shapes under one name in a log never rewritten | Owner, 2026-12-20 | — | — |
| D2 | Store raw cumulative readings; code derives per-phase figures | Store per-phase deltas: the model computes them and nothing can check them later | Owner, 2026-12-20 | — | — |
| D3 | Readings wait in a sidecar log written by `review-log.py` and committed with the others | Context only: lost at compaction and across sessions | Owner, 2026-12-20 | Adds a third log that every logs-only check must know (AC8), including `configure` (a `RISK.md` High path) | — |
| D4 | Readings at phase ends only | Start and end readings: a fresh session has no `usage` before its first turn ends | default, Medium, A4 | — | — |
