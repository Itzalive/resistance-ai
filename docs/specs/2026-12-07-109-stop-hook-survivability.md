# Spec: warn at the end of a turn when Medium or High work has no survivability (#109)

Triage: Small. Risk: High (`RISK.md`: `hooks/**`). Lenses: ai-and-model, agent-actions. Starts at: specifying-work-items.

**Status:** `[SPEC-APPROVED]` by the owner on 2026-12-07, after the Opus audit (`APPROVED - INDEPENDENT AUDIT`, round 3). The owner re-accepted question 1 at its restated cost.
#109's open trigger ("you make a recommendation and apply it", 2026-12-07); this spec is that recommendation.

## Assumptions surface

**What is being decided.** #109's PR trigger shipped in #112 (`pr-gate-check.py`). The other trigger, "the final
message on a plan's branch", has no tool event. The A4 misses ended the run without opening a PR or loading `ship`,
so only an end-of-turn check reaches them.

**Recommendation.** A `Stop` hook in `hooks/hooks.json` that runs `pr-gate-check.py` (one script, one rule for the
item and its class) and, when the survivability condition holds, makes Claude continue for one more turn with the
warning, so at plan end it runs survivability, and otherwise tells the user in one line that it hasn't run. Only the survivability half fires at `Stop`; the
code-review half stays on the PR trigger, because a turn ending before code review is the normal state of most work.

| id | Assumption | VERIFIED / UNVERIFIED | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | A `Stop` hook can make Claude continue with text Claude sees: `{"decision": "block", "reason": ...}` on stdout, exit 0 | VERIFIED (docs) | High | code.claude.com/docs/en/hooks, Stop decision control: "`decision` `"block"` prevents Claude from stopping"; "`reason` ... Tells Claude why it should continue" | Remove the hook entry |
| A2 | `stop_hook_active` is true when Claude is already continuing because of a stop hook, so checking it stops a loop | VERIFIED (docs) | High (a wrong loop guard is R1) | Same page: "`stop_hook_active` field is `true` when Claude Code is already continuing as a result of a stop hook". Claude Code also ends the turn after eight consecutive continuations | — |
| A3 | `Stop` fires for the main agent only; a subagent's end is `SubagentStop`, which this hook doesn't register | VERIFIED (docs) | Low | "Runs when the main Claude Code agent has finished responding" | — |
| A4 | The condition is the PR trigger's, unchanged: the last `CODE_REVIEW` entry logged since the branch head's last commit that changes anything but `.review_log.jsonl` and `.run_records.jsonl` (`LOGS`) records the item as `medium` or `high`, and the log has no `SURVIVABILITY` entry with that `item_id`. Unknown or Low class: silent. At `Stop` only, one more condition (A10) | VERIFIED | Medium | `pr-gate-check.py` `warnings()`, inline at `:131-138` today (moved into a shared function by this item); `tests/scripts/test_pr_gate_check.py:206,223,247` | Revert |
| A5 | **Once per item per session.** Silent when the session's transcript (`transcript_path`) already holds this hook's marker for the item. Not silenced by a final message that merely mentions survivability: both A4 misses #109 was filed for did (audit round 1). Without this, every turn end in the window between code review and survivability, including unrelated chat, would be held | VERIFIED by probe (2026-12-07, Claude Code 2.1.339, `claude -p` with a test `Stop` hook): Claude saw the `reason` and acted on it; the second stop had `stop_hook_active` true; the transcript at `transcript_path` holds the marker in a `user` line, a `hook_blocking_error` attachment and a `stop_hook_summary` line, with non-ASCII written as raw UTF-8 (no `\u` escapes). The fallback below is not needed. If it doesn't, the fallback is a marker line under `git rev-parse --git-common-dir` (a worktree's `.git` is a file) keyed by session id | Medium | Docs: "process the transcript to avoid blocking on a condition that will never resolve" | Revert |
| A6 | Fails open: any error, a missing `python3`, no git repository or no log means no output and exit 0. The hook never blocks on its own failure | VERIFIED pattern | High | `hooks.json`'s existing `command -v python3 ... \|\| exit 0`; `pr-gate-check.py` `main()` catches every exception | Revert |
| A7 | Cost at every turn end in every session: two `git` calls (timeouts: 10 s at `PreToolUse`, 5 s at `Stop`) and a read of the log, only inside a git repository that has `.review_log.jsonl`; the transcript is read only when the condition already holds. inside the hook's 15 s (not the 600 s default); a hook timeout is non-blocking anyway | VERIFIED (docs for the default) | Medium | Docs: "Defaults: 600 for `command`" | Change the timeout |
| A8 | The item id is quoted back only when it matches the PR hook's `ITEM` pattern, else "this item": the log is repository text, and the `reason` reaches the model | VERIFIED | High | `pr-gate-check.py` `ITEM`. Every non-matching id shares the marker "(this item)", so one such warning silences another: fail-open, accepted | — |
| A10 | At `Stop`, the last `CODE_REVIEW` must be `APPROVED`. After a `REJECTED` round the fix loop is running, and survivability comes after code review (`executing-plans` plan end); the PR trigger never sees this case because a PR opens after approval | VERIFIED | Medium | `pr-gate-check.py:130` takes any verdict (`test_a_rejected_review_still_counts_as_run`); `executing-plans/SKILL.md` plan end | Revert |
| A11 | Dropped (audit round 2): a run record isn't proof `ship` ran. `build` writes one before its final message when the run stops in the build phase (`build/SKILL.md:41,45`), which is the A4 miss itself, and a record doesn't say which `ship` option was chosen. So `ship`'s Option 3 and the High-pending path get the warning too, at the R4/R7 cost: one turn in which Claude says survivability hasn't run | — | — | — | — |
| A9 | Copilot CLI and pi read the same `hooks.json` only where they support `Stop`; elsewhere the entry is ignored and `ship`'s Survivability bullet remains the guard | UNVERIFIED | Low | Their hook formats are outside this repo | — |

**High questions for the owner** (the rest are decided above):

1. **Blocking once is the mechanism.** A `Stop` hook can't add a passive note the way the PR hook does: Claude sees it
   only by continuing. So the warning costs one extra turn, once per item per session (A5), whenever a Medium or
   High item has an approved code review and no survivability (A10). That includes a turn
   that legitimately stops to ask you something in that window. Recommended: accept. *Restated after audit round 1:*
   the continuation starts survivability (a mutation and chaos run, minutes long) only when the run is at plan end;
   otherwise it costs one turn in which Claude tells you in one line that survivability hasn't run, and stops.
2. **Scope:** survivability only at `Stop` (code review stays on the PR trigger). Recommended: accept.

**Shard evaluation:** one work item; no split.

## What changes

**Trigger.** Claude Code's `Stop` event: the main agent has finished its turn. `hooks/hooks.json` gains a `Stop`
entry (no matcher; `Stop` takes none) that runs `pr-gate-check.py` the way the `PreToolUse` entry does, behind the
same `command -v python3 || exit 0` guard, with `"timeout": 15`. `hook_event_name` `Stop` takes the Stop path; any other value, or none, takes today's path unchanged.

**Ownership.** This item owns the end-of-turn check only. The PR check (#73, #109's PR trigger) is unchanged.
`ship`'s Survivability bullet stays the guard for any harness without `Stop` (A9).

**What the script does at `Stop`.** `pr-gate-check.py` reads `hook_event_name`. For `PreToolUse` it does what it
does today. For `Stop`:

1. If `stop_hook_active` is true, exit 0 with no output (A2).
2. Find the git root from `cwd`. No repository or no `.review_log.jsonl`: exit 0, no output.
3. Apply the survivability condition (A4): the survivability half of `warnings()` (`pr-gate-check.py:131-138`), moved into a function that both the PR check and the Stop check call. At `Stop`, a missing `CODE_REVIEW` gives no output, not the code-review warning. The condition: the last `CODE_REVIEW` entry logged
   since the branch head's last commit outside `.review_log.jsonl` and `.run_records.jsonl` (`LOGS`, `pr-gate-check.py:39`) records its item as `medium` or `high`, its `verdict` is `APPROVED` (A10), and no
   `SURVIVABILITY` entry has that `item_id`. Otherwise: no output. At `Stop` each `git` call times out at 5 s.
   The code-review half of the PR check does not run at `Stop`.
4. Once per item per session (A5). Stay silent if the transcript at `transcript_path` already contains this hook's
   marker for the item. `last_assistant_message` is not read.
   The marker is the `reason`'s first line, `resistance-engine: survivability check (<item>)`. Read at most the last
   2 MB of the transcript. An unreadable transcript counts as not warned. The plan's first task is a `claude -p` probe: if the transcript doesn't hold the `reason`, this transcript check is replaced by a marker line under `git rev-parse --git-common-dir` keyed by `session_id`, and this spec is amended. The probe also checks how the transcript (JSONL) escapes the marker, and the check matches that form.
5. Otherwise print `{"decision": "block", "reason": "<text>"}` and exit 0. The text: the marker line, then "`.review_log.jsonl`
   records <item> as <Class> risk in its last `CODE_REVIEW` entry, and has no `SURVIVABILITY` entry for it. Medium
   and High work runs `resistance-engine:survivability` before it ships. If this run is at plan end (the plan's last
   task is done, or the work is ready to ship), run and log it now. Otherwise don't start it: tell the user in one
   line that survivability hasn't run for <item>, and stop." The item is shown as it is only when it matches `ITEM`; otherwise "this item" (A8).

Any exception: no stdout, a one-line note on stderr, exit 0 (A6). A non-zero exit or exit 2 is never used, because
exit 2 at `Stop` blocks.

**What doesn't happen.** No file is written unless the probe selects A5's fallback. Survivability isn't started off plan end. No turn is held twice for the same item in a session, unless the session's transcript has grown by more than 2 MB since the warning; then it can be held once more. No turn is held
for Low work, for a branch with no approved code review since its last commit, or after survivability is logged. A
branch kept without survivability (`ship` Option 3, or High work waiting for the owner) gets the one-line notice once
per session: accepted (R4).

## Acceptance criteria

- AC1: Given an `APPROVED` Medium `CODE_REVIEW` entry logged after the last non-log commit and no `SURVIVABILITY`
  entry for its item, when `Stop` fires with `stop_hook_active` false, then stdout is a `block` decision whose `reason` starts with
  the marker line for that item.
- AC2: Given the same log, when `stop_hook_active` is true, then there is no output and exit 0.
- AC3: Given the AC1 log, when `Stop` fires and the transcript's last 2 MB hold the marker for that item, then there
  is no output.
- AC3b: Given the AC1 log, when `Stop` fires and the transcript holds only a marker for a different item, or the
  item's marker only more than 2 MB before its end, then stdout is the block decision.
- AC3c: Given the AC1 log, no marker, and `last_assistant_message` "The reviewer's mutation runs stand in for the
  mutation part of survivability, and the chaos probe was not run.", when `Stop` fires, then stdout is the block
  decision.
- AC4: Given a `SURVIVABILITY` entry for the item, or a Low or classless `CODE_REVIEW`, or no `CODE_REVIEW` since the
  last non-log commit, when `Stop` fires, then there is no output.
- AC4b: Given the AC1 log but the last `CODE_REVIEW`'s verdict `REJECTED`, when `Stop` fires, then there is no output.
- AC4c: Given the AC1 log and a `.run_records.jsonl` record for the item logged after that `CODE_REVIEW` (whose
  `reviews` hold `CODE_REVIEW` and no `SURVIVABILITY`), when `Stop` fires, then stdout is the block decision.
- AC4d: Given the AC1 log and a payload with no `hook_event_name` and a non-PR Bash command, then stdout is empty; with
  `gh pr create` as the command, then stdout is today's `PreToolUse` warning.
- AC5a: Given no git repository, no log, or a malformed payload, when `Stop` fires, then exit 0 and stdout is empty.
- AC5b: Given the AC1 log and a `transcript_path` that can't be read, when `Stop` fires, then stdout is the block
  decision and exit 0.
- AC6: Given an item id that doesn't match `ITEM`, when `Stop` fires, then the reason says "this item", not the id.

## Risk

**Class:** High (floor: `RISK.md` names `hooks/**`). Lenses: ai-and-model, agent-actions. The script itself is under
`skills/recording-runs/scripts/`, which `RISK.md` doesn't name, but the `hooks.json` entry that runs it at every turn
end is High.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The hook holds every turn open, or loops, in every session of every plugin user | ai-and-model, availability | 3 × 2 = 6 | High (floor) | `stop_hook_active` (A2); once per item per session (A5); Claude Code's own cap of eight continuations; AC2, AC3 |
| R2 | Repository text (an `item_id` in the log) is quoted into the `reason`, which Claude reads as an instruction to continue | ai-and-model | 3 × 1 = 3 | High (impact 3) | Only an id matching `ITEM` (`[\w.#/-]{1,80}`) is quoted, else "this item" (A8, AC6); the rest of the text is fixed |
| R3 | A bug or a slow `git` blocks every turn end or adds latency to it | availability | 2 × 2 = 4 | Medium | Fails open: every exception means exit 0 and no stdout (A6, AC5); `git` calls time out at 5 s at `Stop`; the hook at 15 s; the condition is checked before the transcript is read |
| R4 | A false positive holds a turn that legitimately stops (the owner is asked something in the window) | correctness | 2 × 2 = 4 | Medium | Accepted by the owner (section 1, question 1): one extra turn, once per item per session (once more after the transcript grows 2 MB past the warning); narrowed by A10 (approved review only); a branch kept without survivability (`ship` Option 3, High pending) also gets it once (A11 dropped) |
| R5 | A false negative: the transcript check silences a session that never saw the warning | correctness | 2 × 1 = 2 | Low | The marker names the item; a marker for another item doesn't silence (AC3b); the plan's first-task probe confirms the transcript holds the reason |
| R7 | The continuation makes Claude start survivability (minutes of mutation and chaos runs) that nobody asked for, in a session doing unrelated work on a Medium branch | agent-actions | 2 × 2 = 4 | Medium | The `reason` says to run it only at plan end and otherwise to tell the user in one line and stop; A10 narrows the window; once per item per session |
| R6 | A large transcript is read at every qualifying stop | availability | 1 × 2 = 2 | Low | Read only when the condition holds, and only the last 2 MB |

### Threat model (CIA)

- **Confidentiality.** The hook reads `.review_log.jsonl`, git metadata and the session transcript, all local to the
  user's machine, and sends nothing anywhere. Its `reason` holds an item id and a class from the repository's own
  log. No network call, no new file written (A5's fallback, if the plan's probe needs it, writes one line under `git rev-parse --git-common-dir` with the
  session id and item id, nothing else). Evidence: `pr-gate-check.py` imports only `json`, `re`, `subprocess`, `sys`,
  `datetime`, `pathlib`.
- **Integrity.** Untrusted input is the review log (anyone who can commit to the repository writes it) and the
  transcript (which holds tool output and web content). Neither is executed or interpreted: the log is parsed as JSON
  and compared by fixed field names; the transcript is searched for a fixed marker string. The only text passed to
  the model is fixed wording plus an `ITEM`-filtered id (R2). A forged transcript line containing the marker can only
  silence the hook, which is the fail-open direction already accepted. `git` runs with fixed arguments, no shell.
- **Availability.** The hook runs at every turn end. It fails open (A6), is bounded by timeouts (A7), can hold a turn
  at most once per item per session (A5) and never when Claude is already continuing (A2). Removing the `Stop` entry
  from `hooks.json` undoes it entirely.
- **Least privilege.** Reads only; the one possible write is A5's fallback marker under `git rev-parse --git-common-dir`. No new tool, no
  permission, no network.
- **Supply chain.** Standard library only; no new dependency.

## Future work

- If the Stop check proves noisy (R4), make it opt-out in `.claude/resistance-engine.json` (`configure`, a High path):
  small, low priority.
- #121 (a content-anchored cut-off) and this hook both read the logs by position or time; if the logs gain an
  item-to-branch link, the condition could use it instead of "since the last commit": medium effort, later.
- Copilot CLI and pi `Stop` equivalents (A9), when their hook formats support one: small.

## Evidence (grounding, 2026-12-07)

| Claim | Result | Evidence |
|---|---|---|
| `pr-gate-check.py` imports only the standard library | confirmed | lines 29–36: `json`, `re`, `subprocess`, `sys`, `datetime`, `pathlib` |
| `ITEM` is `[\w.#/-]{1,80}` and filters the quoted id | confirmed | `:55`; used at `:135` |
| `git` runs with an argument list, no shell, 10 s timeout | confirmed | `:85` |
| Two `git` calls per check | confirmed | `:112` `rev-parse --show-toplevel`, `:115` `log -1` |
| The survivability condition is a shared function | refuted, so step 3 moves it into one | inline in `warnings()` at `:131–138`, after the code-review check (`:125–129`) |
| The condition as A4 states it | confirmed | `:115` excludes `LOGS`; `:123` `logged >= since`; `:130` `reviews[-1]`; `:131` `GATED`; `:133` `SURVIVABILITY` by `item_id` |
| `main()` fails open | confirmed | `:152–154` catches `Exception`, notes it on stderr, returns 0 |
| `main()` handles only `PreToolUse` today | confirmed | `:145` `opens_pr`, `:150` `hookEventName: "PreToolUse"` |
| `hooks.json` guards Python hooks with `command -v python3 … \|\| exit 0`; no `Stop` entry or `timeout` today | confirmed | `hooks/hooks.json:20,31`; `grep '"timeout"\|"Stop"'` finds nothing |
| A test pins the `PreToolUse` entry; the survivability warning is tested | confirmed | `tests/scripts/test_pr_gate_check.py:66`; `:206`, `:223`, `:247` |
| `RISK.md` makes `hooks/**` High; the script's folder isn't named | confirmed | `RISK.md:7` |
| `ship`'s Survivability bullet is the fallback | confirmed | `skills/ship/SKILL.md:14` |
| `Stop` semantics (A1–A3, the 600 s default) | docs only | code.claude.com/docs/en/hooks; A5's transcript question is settled by the plan's probe |
