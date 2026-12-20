# #185: Record each session's real usage in run records

**Status:** Draft, under review. Q1–Q3 answered (D1–D3). Open questions Q4–Q7 (High, from the risk-assessor) wait for the owner, with the request for approval.
**Triage:** Work item. Risk: High (floor: changes the stored shape of `.run_records.jsonl`, an append-only log that is never rewritten). Lenses: data-integrity, correctness, ai-and-model, privacy. Starts at: specifying-work-items.
**Shards:** one document for now. #185 names no feature and the repo has no architecture model. The change is one behaviour (record usage) across one schema, four scripts in two skills (`review-log.py`, `pr-gate-check.py`, `changes.py`, `gather.py`) and the skills that call them. K7 rechecks the split once Q4–Q7 are answered.
**Issue:** #185 (discovered from #63, whose E11 measurement consumes this shape).

## Problem

Run records can't say what an item cost. `tokens` is empty in every new-engine record the issue examined (forrest-assistant #107, 2026-12-13 to 2026-12-19), because a session doesn't know its own usage (#185). The owner asked on 2026-12-20 whether #107 S2 cost more than the item before it, and the answer had to be pieced together from the session API by hand. #63 is about to move to a fresh session per phase to cut cost, and its E11 case needs per-phase figures to show whether that works.

The figures exist: in a cloud session, `get_session` returns the session's cumulative `usage` (F1–F3 below). This item records them as they are returned, at each phase end, and carries them into the run record. It never estimates.

## Slices

1. **Readings and the record** (AC1–AC6, AC8, AC10a, AC11–AC14): `review-log.py usage` writes a validated reading to a sidecar log. `run-record` folds the item's new readings into the record. The four phase skills take a reading at each phase end. The logs-only checks (commit, PR gate, `changes.py`, `ship`, `configure`) treat the sidecar as a log. This slice is shippable alone, and #63 can consume it.
2. **Per-phase figures** (AC7, AC9, AC10b, MNC6, and R9's two standards lines): `gather.py` derives each reading's difference from the previous reading of the same session, so a retrospective can compare items and phases by cost.

## Behaviour rules

- **R1 (D1).** Usage goes in a new optional run-record field `usage`. `tokens` and the review entry's `--tokens` keep their shape and meaning.
- **R2 (D2).** A reading is the `claude-code-remote` server's `get_session` `external_metadata.usage`, copied as returned under the same names (`input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `cost_usd`), with the id of the session it describes (`ccr.id` in the same response, F6), and no other field of the response, the item, the phase that ended, and the time the CLI wrote it. No reading holds a computed figure, and the model never subtracts.
- **R3 (D3).** A reading is written only by `review-log.py usage`, to a sidecar log in the log folder. It is append-only, kept by the same folder rule and `committed`/`main-checkout` setting as the other two logs, and committed with them by `review-log.py commit`, with a union merge like theirs.
- **R4 (D4).** A phase (`explore`, `design`, `build`, `ship`) takes one reading when it ends: when it hands off to another phase, and when the run stops in it, before the run record. `ship` takes its reading just before writing the record. A reading reflects the session as of its last completed turn (F3).
- **R5 (D8).** `run-record` folds into the record, as `usage.readings`, every reading of the record's item that none of the item's earlier run records already holds. A reading is identified by its session id, phase and `ts`. Readings are ordered by `ts`. Matching by identity rather than by time keeps a reading and a record written in the same second, or on containers with skewed clocks, from being dropped or counted twice. A sidecar line that can't be parsed or fails R7's checks (a damaged union merge, a hand edit) is never folded. `run-record` still writes the record and names the line on stderr. With no such reading, the record has no `usage` field. A caller-supplied `usage` field is refused: only the CLI writes it.
- **R6 (D5).** When the `get_session` tool isn't available, or it returns no `usage`, the phase writes no reading and says so in one line of the run's final message. Nothing is estimated, and nothing is written as zero. When the CLI refuses a reading (R7), the phase reports the refusal the same way and never re-enters changed figures.
- **R7 (D6).** The CLI refuses (exit 2, nothing written) a reading with:
  - a count that isn't a non-negative integer, or a `cost_usd` that isn't a non-negative number;
  - a phase outside the four;
  - a session id that isn't `session_` followed by letters, digits, `-` or `_`;
  - any figure lower than the highest value of that figure already in the sidecar for the same session. Cumulative figures never fall, so a lower one is a transcription error. Comparing with the maximum rather than the previous line keeps the check valid when union merges interleave lines. Sidecar lines that can't be parsed or fail these checks are left out of the maximum, with a warning naming them.
- **R8 (D7).** `gather.py` reports, for each reading of a record in its scope, the difference from the same session's previous reading. That previous reading comes from the whole run-records log and the sidecar, whatever the scope. A reading is one reading wherever it appears: copies with the same identity (R5) count once. A session's readings are ordered by their figures, which never fall, and then by `ts`, so a reading taken on another container's clock still falls in place. A reading with no earlier reading of its session anywhere in the logs is reported as cumulative from the session's start and marked so. "First in scope" is never treated as "first in the session". `gather.py` judges nothing: comparing items and phases is the retrospective's work.

- **R9 (D9).** An item's cost is always taken from `gather.py`'s derived differences (R8), never from raw readings, which are cumulative for a whole session. The skills that estimate cost from run records (`planning-features` and `specifying-features` standards) say so.

## Capability grounding

- `review-log.py` has the subcommands `append`, `run-record` and `commit` (`review-log.py:545-569`). `LOG_NAMES` (`:49`) maps subcommands to the two logs and drives `commit_logs`, `commit_guard` and `union_lines`. `validate_run_record` (`:459`) refuses unknown fields and requires `tokens` as `{str: int}` (`:484`).
- `commit` stages only the logs that exist, plus `.gitattributes` when it adds a `merge=union` line (`:673-730`). It never pushes.
- `pr-gate-check.py` finds "the branch's last real commit" by excluding the two logs and `.gitattributes` (`:51-52`, `:127-131`). A commit that touches a third file would count as real and hide an earlier `CODE_REVIEW`. So the sidecar must join `LOGS` there.
- Other places that name only two logs:
  - `changes.py:45` (`marker_only`);
  - `ship` SKILL.md's uncommitted-files check (`:143`, `:146`);
  - `configure` SKILL.md `:24` (a High path in `RISK.md`).
- `gather.py` and `candidates.py` read run records with `.get` and tolerate extra fields. No script reads `tokens`.
- Models also read run records:
  - `skills/planning-features/references/standards.md:76` and `skills/specifying-features/references/standards.md:98` tell a model to fit cost per plan and per task from `.run_records.jsonl`;
  - `running-retrospectives` prints an item's records whole (`SKILL.md:47`).

  So raw readings would reach a model as if they were an item's cost, unless R9 holds.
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
| F6 | The same response carries the session's id at `ccr.id`, in the form `session_` followed by letters and digits | VERIFIED | This session's `get_session` responses on 2026-12-20: `"ccr":{"id":"session_016vQTfsgnDrPGTLhU6hjKXn", …}` |
| F5 | Readers of `.run_records.jsonl` (`gather.py`, retro scripts) tolerate an unknown optional field | VERIFIED | `gather.py` reads fields with `.get`; only `review-log.py` validates, on write |

### Assumption log

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | Usage goes in a **new optional field `usage`**; `tokens` keeps its shape and meaning (subagent counts per phase, often `{}`) | VERIFIED (decided: D1) | High: Q1 | `tokens` is `{phase: int}` and required on every record since 0.9.3; reusing it with a new shape makes old and new records ambiguous to every reader | Records with the field can't be rewritten; a later version can stop writing it |
| A2 | The record stores **raw cumulative readings**, not deltas: each reading is `get_session`'s numbers as returned, with the `session_id` and the phase boundary it was taken at. Per-phase figures are derived by code (the retrospective's `gather.py`) as the difference between consecutive readings of the same session, never by the model | VERIFIED (decided: D2) | High: Q2 | A model doing subtraction over 9-digit numbers is a correctness risk, and a stored delta can't be checked against its source afterwards | As A1 |
| A3 | Readings persist between a phase-end reading and the run record in a **sidecar log written only by `review-log.py`** (a new `usage` subcommand), keyed by item and session, and `run-record` folds the item's readings into the record. Under `committed` the sidecar is committed with the other two logs, so a reading from one session reaches a run record written in a later one (#63's session-per-phase) | VERIFIED (decided: D3) | High: Q3 | A reading held only in context is lost at compaction, and a phase that hands off writes no record | A new file in the log folder; can be dropped by a later version |
| A4 | One reading at each phase **end** only (R4), not at its start too. The first draft proposed start and end readings; at a fresh session's first turn `usage` doesn't exist yet (F3), so a start reading would be missing or zero. Consecutive end readings tile the session with no gap or double count. The turn that takes a reading is counted in the next phase, and a session's last turn after its last reading isn't counted at all | VERIFIED (F3) | Medium, *applied unless you object* | F3 | Add start readings in the phase skills; the sidecar shape allows it |
| A5 | When `get_session` is absent or returns no `usage`, nothing is recorded: the field is left out, never zero or estimated, and the phase's final message says usage wasn't available | VERIFIED (issue acceptance) | Medium, *applied unless you object* | Issue acceptance; F4 | Revert R6 in the phase skills |
| A6 | `review-log.py` validates each reading (R7): the counts are non-negative integers, `cost_usd` is a non-negative number, the session id is `session_` followed by letters, digits, `-` or `_`, the phase is one of the four, and no figure is lower than the session's highest earlier value of that figure | UNVERIFIED | Medium, *applied unless you object*; listed with Q6 | `count()` and `one_of()` already exist in `review-log.py` | Revert. A figure too high blocks the session's later readings until a person removes the line; the phase reports each refusal (R6) |
| A7 | `running-retrospectives` gets per-phase and per-item cost from the readings (the issue's last scope bullet). It is part of this item only as far as `gather.py` exposing the derived deltas; any judgement on them stays with the retrospective | UNVERIFIED | Medium, *applied unless you object* | Issue scope | revert |
| A8 | `run-record` folds the item's readings that none of its run records already holds, matched by session id, phase and `ts` (R5). This works like "only this run's reviews" but matches by identity, not by time | UNVERIFIED (a default, by analogy) | Low | SKILL.md "Only this run's reviews", by analogy | revert |
| A9 | An item's cost comes only from `gather.py`'s derived differences, and the two standards that estimate cost from run records say so (R9) | UNVERIFIED | Medium, *applied unless you object* | Opus audit: `skills/planning-features/references/standards.md:76`, `skills/specifying-features/references/standards.md:98` read run records for cost | Revert the two standards lines |

### Questions put to the owner (answered: D1–D3)

**Q1 — New field, or reuse `tokens`?** Recommended: a new optional `usage` field (A1). `tokens` stays as it is. Reusing it would mean a second shape under the same name in a log that is never rewritten.

**Q2 — Raw readings or deltas in the record?** Recommended: raw cumulative readings, with code deriving per-phase figures (A2). The alternative, a per-phase delta object `{phase: {input, output, cache_read, cache_write, cost_usd, session_id}}`, is closer to the issue's sketch and easier to read by eye, but the model computes it and nothing can check it afterwards.

**Q3 — Where readings wait until the record is written?** Recommended: a sidecar log written by `review-log.py` and committed with the others (A3). It is a new stored file. The alternative is keeping readings in context until the record, with no new file. That works only when a whole run is one session with no compaction, which #63 is moving away from.

Record shape (illustrative; the design document fixes the exact names):

```json
"usage": {"readings": [
  {"session_id": "session_01…", "phase": "design", "input_tokens": 21, "output_tokens": 4153,
   "cache_read_tokens": 812984, "cache_write_tokens": 117391, "cost_usd": 0.94, "ts": "2026-12-20T19:12:42Z"},
  {"session_id": "session_01…", "phase": "build", "input_tokens": 578, "output_tokens": 12838,
   "cache_read_tokens": 1636788, "cache_write_tokens": 142257, "cost_usd": 1.44, "ts": "2026-12-20T19:16:24Z"}
]}
```

## Risk

Risk: High (floor: a new stored shape in an append-only log, and a new stored file). Lenses: data-integrity, correctness, ai-and-model, privacy.

**Who could be harmed, and how.**
- Anyone who can read a repository where the logs are committed sees what the sidecar holds (Q7).
- The owner and any plugin user would act on wrong cost figures. A figure that is estimated, zero, mistyped or charged to the wrong phase would steer process decisions such as #63's session-per-phase.
- A plugin user whose logs are committed to a public repository would publish per-item spend (`cost_usd`) and session ids. Session ids already appear in commit trailers in this repo. Spend is new.
- Any branch could hit a logs-only check that doesn't know the sidecar. The PR gate would warn falsely, and `configure` or `ship` would stop on "uncommitted work".

**Must never happen.**
- A reading written by anything but the CLI, a `usage` field not folded from the sidecar, or a figure estimated or filled with zero (R3, R5, R6; AC3, AC5, AC6). These rules check absence and shape. Whether a figure was copied faithfully is Q6.
- A record valid today being refused (MNC1, MNC2).
- A log-only commit hiding a `CODE_REVIEW` from the PR gate (AC8, MNC4).
- A reading lost between a phase end and the record within one session, including at compaction (R3, AC2). Loss across a session hand-off, or under `main-checkout`, is Q5.

**Accepted risks:** none yet. Q4–Q7 propose them for the owner's sign-off with `[SPEC-APPROVED]`.

## Acceptance criteria

- **AC1.** Given a cloud session whose `get_session` returns `usage`, when a phase ends, then the sidecar gains one reading with the item, session id, phase, the five figures exactly as returned, and a `ts`, and no other field of the response.
- **AC2.** Given readings of item X that none of X's run records holds, some written in an earlier session on the same branch, when `run-record` writes X's record, then `usage.readings` holds exactly those readings, ordered by `ts`.
- **AC3.** Given that every reading of X is already held by one of X's run records, or that X has none, when `run-record` writes X's record, then the record has no `usage` field.
- **AC4.** Given a reading that breaks any check in R7, when `review-log.py usage` runs, then it exits 2 with a message naming the field, and the sidecar is unchanged.
- **AC5.** Given a run-record input that contains `usage`, when `run-record` runs, then it exits 2 and writes nothing.
- **AC6.** Given a session where `get_session` is unavailable or returns no `usage`, when a phase ends, then no reading is written and the final message says usage wasn't available.
- **AC7.** Given records whose readings for session S have outputs 4,153 then 12,838, with both readings also in the sidecar, when `gather.py` reads them, then it reports the first as cumulative from S's start (4,153, marked so) and the second as 8,685. Every other figure is handled the same way.
- **AC8.** Given a commit by `review-log.py commit` that touches only the logs, the sidecar and `.gitattributes`, when the logs-only checks look at it, then each treats it as log-only. The PR gate still finds the earlier `CODE_REVIEW` for HEAD. `changes.py` counts sidecar lines as neither run nor review lines, so a commit whose added lines are a retrospective marker plus sidecar lines is still marker-only. `.gitattributes` has a `merge=union` line for the sidecar. Neither `ship` nor `configure` stops on the sidecar.
- **AC9.** Given session S read for item A and then for item B, when `gather.py --item B` runs, then B's first reading's difference is taken from A's reading, not reported as cumulative from S's start.
- **AC10a.** Given sidecar lines for session S out of `ts` order after a union merge, when a new reading for S that is at least as high as every earlier figure is written, then the CLI accepts it.
- **AC10b.** Given the same out-of-order lines, when `gather.py` reads them, then it derives the differences in the order R8 sets.
- **AC11.** Given a reading and a run record for the same item written in the same second, when the item's next run record is written, then the reading appears in exactly one of the two records.
- **AC12.** Given the CLI refuses a reading, when the phase ends, then its final message reports the refusal, and no second reading with changed figures is written for that phase.
- **AC13.** Given a sidecar line for item X that can't be parsed, or parses but fails R7's checks, when `run-record` writes X's record, then the record is written without that line, and stderr names it.
- **AC14.** Given a sidecar line for session S that can't be parsed, or parses but fails R7's checks, when a new reading for S is written, then the line is left out of S's maximum, and the CLI warns naming it.

## Open questions

High risks from the risk-assessor (R1–R4 of its register). Each goes to the owner with the `[SPEC-APPROVED]` request, with a recommendation.

- **Q4 (risk R1): the turn lag is bigger than one turn.** A reading reflects the session only as of its last completed turn (F3). So a phase that finishes inside its session's first turn records nothing; that is #63's session-per-phase case. Phases that end in the same turn all get the same figures, and that turn's work is charged to whichever phase reads next. The options:
  - **(a)** Accept this as it is, and restate the acceptance as "real figures as of each reading's last completed turn".
  - **(b) Recommended.** Also allow a final reading of a *finished* session, taken by id by a later session (the next phase's session under #63, or the session that started it). It is written with the same CLI and marked `final`. `gather.py` uses it for that session's last difference. A final reading carries the finished session's id, not the caller's. R8's figures-first ordering places it correctly even with another container's clock. Self-readings stay as R4 says. With (b), a session that nobody reads afterwards still loses its last turn: in a run with no #63 hand-off, that is the turn the run ends in.
  - **(c)** Take the reading at the start of the next turn. Rejected: the session may never have a next turn, and a model can't reliably defer a step to a turn it doesn't know will come.
- **Q5 (risk R2): readings carried between sessions.** A run that stops in a phase already writes its run record, which folds the readings, and commits the logs under `committed`. A hand-off inside one session keeps the same working tree. What remains is a hand-off to another session (#63) before any record is written, and `main-checkout` mode in a cloud container, where nothing is committed. **Recommended:** an accepted risk. Carrying uncommitted readings across sessions belongs to #63's handover, which commits and pushes them. Under `main-checkout`, readings live and die with the container, as its logs already do.
- **Q6 (risk R3, and A6/D6): figures the CLI can't check.** The model copies the figures. The CLI can't tell a copied figure from an invented one, or a wrong item id. One too-high figure makes the never-falls check (R7) refuse every later correct reading from that session. **Recommended:** pass the `get_session` response whole to `review-log.py usage --from <file>`, so the CLI takes the session id and the five figures from known paths and refuses anything else. That leaves the model one copy of a JSON blob, not a choice of fields. Accept the rest: an invented or mistyped blob, and the block one too-high figure causes, which the phase reports (R6).
- **Q7 (risk R4): published spend.** `run_logs` defaults to `committed`, so after an upgrade every plugin user commits `cost_usd` and session ids, and a public repository publishes them. Once pushed, they can't be recalled. The options:
  - **(a) Recommended.** Accept it, and say so where users read before upgrading: the release note, and the README's logs line (`README.md:101`).
  - **(b)** Record usage only when `.claude/resistance-engine.json` opts in. That file is a High path, and the owner's own repos would then need the setting.
  - **(c)** Keep `cost_usd` out of committed files: record the token counts only. This narrows D3; the cost can be recomputed from tokens and the price at the time.

## Known issues

- **K1** (minor). Under an explicit `run-record --log PATH`, where `run-record` reads the sidecar from: beside the given log, or from an explicit flag. The design fixes it, and MNC1 holds either way.
- **K2** (minor). A contract test that finds every logs-only list (two-log tuples and prose), so a fourth place isn't missed later.

- **K3** (minor). The sidecar's name and every place it joins: `LOG_NAMES`, `.gitattributes`, `pr-gate-check.py` and `changes.py` `LOGS`, `tests/scripts/log_support.py`, `ship:143,146`, `configure:24`, and `test_log_commit_union.py`'s exact text (MNC5).
- **K4** (minor). The `usage` subcommand's input form (flags, or the whole `get_session` response with `--from`; see Q6) and how it reads `ccr.id`.
- **K5** (minor). Eval cases for the phase-skill steps (R4/AC1, R6/AC6, AC12), with `get_session` present, absent, and returning no `usage`.
- **K6** (minor). Where `gather.py` puts the differences, and how it marks "cumulative from the session's start".
- **K7** (minor). Recheck the shard triggers (decision count, the four scripts) once Q4–Q7 are answered: Q4(b) adds a final-reading path.
- **K8** (minor). AGENTS.md's Architecture line ("the only writer of the two logs") and README.md:101 name the sidecar too.
- **K9** (minor). Two readings with the same identity and different figures: the design breaks the tie by figures.

## Must not change

- **MNC1.** Given the SKILL.md example record (`{"item_id": "fix-title-message", "skill": "build", …, "tokens": {}, "friction": []}`), when `run-record` runs with no readings logged, with or without `--log`, then the line it writes is the input plus `ts`, as today.
- **MNC2.** Given a record without `tokens`, or with `tokens: {"planning": "x"}`, when `run-record` runs, then it exits 2, as today.
- **MNC3.** Given `append --tokens 85000`, when the entry is written, then it holds `"tokens": 85000`, as today.
- **MNC4.** Given a branch whose last commit touches only `.review_log.jsonl` and `.run_records.jsonl` after an approved `CODE_REVIEW`, when the PR gate runs, then it gives no "no `CODE_REVIEW`" warning, as today.
- **MNC5.** Given a repository where no reading was ever written, when `commit` runs after an append and a run record, then `.gitattributes` gains exactly the two union lines it gains today, and no sidecar file is created.
- **MNC6.** Given logs with no readings, when `gather.py` runs in any scope, then its output is the same as today's.

## Non-goals

- Estimating usage, or recording any figure when `get_session` gives none. Local CLI and bridge sessions record nothing (F4).
- Per-subagent or per-tool breakdowns: the session total includes subagents (F2), and that is the figure.
- Changing `tokens`, the review entry's `--tokens`, or `executing-plans`' per-group tallies.
- Readings in runs that start outside the four phases (`debugging`, retrospectives, skills run directly). Their records simply carry any readings the item has.
- Judging cost in retrospectives (proposals, thresholds). `gather.py` only exposes the figures (R8).
- #63's E11 measurement, its handover rules, and the friction kind for a hand-back that didn't happen (proposed on #63, 2026-12-12), which #63 owns. What #63 can rely on: a record lists its readings by session id, so readings across sessions can be summed per session.
- Rewriting existing records.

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
