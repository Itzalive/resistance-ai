# #185: Record each session's real usage in run records

**Status:** Draft. Assumptions surface only, waiting on the owner's answers to Q1–Q3 (High) before the spec body.
**Triage:** Work item. Risk: High (floor: changes the stored shape of `.run_records.jsonl`, an append-only log that is never rewritten). Lenses: data-integrity, correctness, ai-and-model. Starts at: specifying-work-items.
**Shards:** one document. #185 names no feature, the repo has no architecture model, and the change is one behaviour (record usage) across one schema, one script and the skills that call it.
**Issue:** #185 (discovered from #63, whose E11 measurement consumes this shape).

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

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | Usage goes in a **new optional field `usage`**; `tokens` keeps its shape and meaning (subagent counts per phase, often `{}`) | High: Q1 | `tokens` is `{phase: int}` and required on every record since 0.9.3; reusing it with a new shape makes old and new records ambiguous to every reader | Records with the field can't be rewritten; a later version can stop writing it |
| A2 | The record stores **raw cumulative readings**, not deltas: each reading is `get_session`'s numbers as returned, with the `session_id` and the phase boundary it was taken at. Per-phase figures are derived by code (the retrospective's `gather.py`) as the difference between consecutive readings of the same session, never by the model | High: Q2 | A model doing subtraction over 9-digit numbers is a correctness risk, and a stored delta can't be checked against its source afterwards | As A1 |
| A3 | Readings persist between the phase start and the run record in a **sidecar log written only by `review-log.py`** (a new `usage` subcommand), keyed by item and session, and `run-record` folds the item's readings into the record. Under `committed` the sidecar is committed with the other two logs, so a reading from one session reaches a run record written in a later one (#63's session-per-phase) | High: Q3 | A reading held only in context is lost at compaction, and a phase that hands off writes no record | A new file in the log folder; can be dropped by a later version |
| A4 | A reading is taken at each phase's start and end (`explore`, `design`, `build`, `ship`), and by any run that ends without a phase. Each reading says it is "as of the last completed turn" (F3), so the final turn before a reading is counted in the next phase, and the session's last turn isn't counted at all | Medium, *applied unless you object* | F3. Consecutive readings tile the session with no gap or double count except that last turn | Change the reading points in the phase skills |
| A5 | When `get_session` is absent or returns no `usage`, nothing is recorded: the field is left out, never zero or estimated, and the phase's final message says usage wasn't available | Medium, *applied unless you object* | Issue acceptance; F4 | — |
| A6 | `review-log.py` validates each reading: the five counts are non-negative integers (`cost_usd` a non-negative number), `session_id` matches `session_[A-Za-z0-9]+`, the phase is one of the four, and within a session the counts never fall | Low | `count()` and `one_of()` already exist in `review-log.py` | revert |
| A7 | `running-retrospectives` gets per-phase and per-item cost from the readings (the issue's last scope bullet). It is part of this item only as far as `gather.py` exposing the derived deltas; any judgement on them stays with the retrospective | Medium, *applied unless you object* | Issue scope | revert |

### Blocking questions (High)

**Q1 — New field, or reuse `tokens`?** Recommended: a new optional `usage` field (A1). `tokens` stays as it is. Reusing it would mean a second shape under the same name in a log that is never rewritten.

**Q2 — Raw readings or deltas in the record?** Recommended: raw cumulative readings, with code deriving per-phase figures (A2). The alternative, a per-phase delta object `{phase: {input, output, cache_read, cache_write, cost_usd, session_id}}`, is closer to the issue's sketch and easier to read by eye, but the model computes it and nothing can check it afterwards.

**Q3 — Where readings wait until the record is written?** Recommended: a sidecar log written by `review-log.py` and committed with the others (A3). It is a new stored file. The alternative is keeping readings in context until the record, with no new file. That works only when a whole run is one session with no compaction, which #63 is moving away from.

Proposed record shape under the recommendations (illustrative; the design document fixes the exact names):

```json
"usage": {"readings": [
  {"session_id": "session_01…", "phase": "design", "at": "start", "input": 21, "output": 4153,
   "cache_read": 812984, "cache_write": 117391, "cost_usd": 0.94, "ts": "2026-12-20T19:12:42Z"},
  {"session_id": "session_01…", "phase": "design", "at": "end", "input": 578, "output": 12838,
   "cache_read": 1636788, "cache_write": 142257, "cost_usd": 1.44, "ts": "2026-12-20T19:16:24Z"}
]}
```
