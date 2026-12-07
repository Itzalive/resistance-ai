# Spec: warn at the end of a turn when Medium or High work has no survivability (#109)

Triage: Small. Risk: High (`RISK.md`: `hooks/**`). Lenses: ai-and-model, agent-actions. Starts at: specifying-work-items.

**Status:** section 1 approved by the owner (2026-12-07); section 2 (main body) for approval. The owner delegated the decision on
#109's open trigger ("you make a recommendation and apply it", 2026-12-07); this spec is that recommendation.

## Assumptions surface

**What is being decided.** #109's PR trigger shipped in #112 (`pr-gate-check.py`). The other trigger, "the final
message on a plan's branch", has no tool event. The A4 misses ended the run without opening a PR or loading `ship`,
so only an end-of-turn check reaches them.

**Recommendation.** A `Stop` hook in `hooks/hooks.json` that runs `pr-gate-check.py` (one script, one rule for the
item and its class) and, when the survivability condition holds, makes Claude continue for one more turn with the
warning, so it runs survivability or says why it didn't. Only the survivability half fires at `Stop`; the
code-review half stays on the PR trigger, because a turn ending before code review is the normal state of most work.

| id | Assumption | VERIFIED / UNVERIFIED | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | A `Stop` hook can make Claude continue with text Claude sees: `{"decision": "block", "reason": ...}` on stdout, exit 0 | VERIFIED (docs) | — | code.claude.com/docs/en/hooks, Stop decision control: "`decision` `"block"` prevents Claude from stopping"; "`reason` ... Tells Claude why it should continue" | Remove the hook entry |
| A2 | `stop_hook_active` is true when Claude is already continuing because of a stop hook, so checking it stops a loop | VERIFIED (docs) | — | Same page: "`stop_hook_active` field is `true` when Claude Code is already continuing as a result of a stop hook". Claude Code also ends the turn after eight consecutive continuations | — |
| A3 | `Stop` fires for the main agent only; a subagent's end is `SubagentStop`, which this hook doesn't register | VERIFIED (docs) | Low | "Runs when the main Claude Code agent has finished responding" | — |
| A4 | The condition is the PR trigger's, unchanged: the last `CODE_REVIEW` entry logged since the branch head's last commit that changes anything but the two logs records the item as `medium` or `high`, and the log has no `SURVIVABILITY` entry with that `item_id`. Unknown or Low class: silent | VERIFIED | Medium | `pr-gate-check.py` `warnings()`; `tests/scripts/test_pr_gate_check.py` | Revert |
| A5 | **Once per item per session.** Silent when the session's transcript (`transcript_path`) already holds this hook's warning for the item, or when `last_assistant_message` names survivability (the run already said why). Without this, every turn end in the window between code review and survivability, including unrelated chat, would be held | UNVERIFIED: whether the transcript records a Stop hook's `reason` is not documented; a probe run decides it in the plan. If it doesn't, the fallback is a marker line under `.git/` keyed by session id | Medium | Docs: "process the transcript to avoid blocking on a condition that will never resolve" | Revert |
| A6 | Fails open: any error, a missing `python3`, no git repository or no log means no output and exit 0. The hook never blocks on its own failure | VERIFIED pattern | High if wrong | `hooks.json`'s existing `command -v python3 ... \|\| exit 0`; `pr-gate-check.py` `main()` catches every exception | Revert |
| A7 | Cost at every turn end in every session: two `git` calls (10 s timeout each) and a read of the log, only inside a git repository that has `.review_log.jsonl`; the transcript is read only when the condition already holds. Command-hook timeout is set to 15 s, not the 600 s default | VERIFIED (docs for the default) | Medium | Docs: "Defaults: 600 for `command`" | Change the timeout |
| A8 | The item id is quoted back only when it matches the PR hook's `ITEM` pattern, else "this item": the log is repository text, and the `reason` reaches the model | VERIFIED | High if wrong | `pr-gate-check.py` `ITEM` | — |
| A9 | Copilot CLI and pi read the same `hooks.json` only where they support `Stop`; elsewhere the entry is ignored and `ship`'s Survivability bullet remains the guard | UNVERIFIED | Low | Their hook formats are outside this repo | — |

**High questions for the owner** (the rest are decided above):

1. **Blocking once is the mechanism.** A `Stop` hook can't add a passive note the way the PR hook does: Claude sees it
   only by continuing. So the warning costs one extra turn, once per item per session (A5), whenever a Medium or
   High item has a logged code review and no survivability. That includes a turn that legitimately stops to ask you
   something in that window. Recommended: accept.
2. **Scope:** survivability only at `Stop` (code review stays on the PR trigger). Recommended: accept.

**Shard evaluation:** one work item; no split.

## What changes

**Trigger.** Claude Code's `Stop` event: the main agent has finished its turn. `hooks/hooks.json` gains a `Stop`
entry (no matcher; `Stop` takes none) that runs `pr-gate-check.py` the way the `PreToolUse` entry does, behind the
same `command -v python3 || exit 0` guard, with `"timeout": 15`.

**Ownership.** This item owns the end-of-turn check only. The PR check (#73, #109's PR trigger) is unchanged.
`ship`'s Survivability bullet stays the guard for any harness without `Stop` (A9).

**What the script does at `Stop`.** `pr-gate-check.py` reads `hook_event_name`. For `PreToolUse` it does what it
does today. For `Stop`:

1. If `stop_hook_active` is true, exit 0 with no output (A2).
2. Find the git root from `cwd`. No repository or no `.review_log.jsonl`: exit 0, no output.
3. Apply the survivability condition (A4), the same function the PR check uses: the last `CODE_REVIEW` entry logged
   since the branch head's last commit outside the two logs records its item as `medium` or `high`, and no
   `SURVIVABILITY` entry has that `item_id`. If no `CODE_REVIEW` qualifies, or the class is Low or unknown: no output.
   The code-review half of the PR check does not run at `Stop`.
4. Once per item per session (A5). Stay silent if `last_assistant_message` contains "survivability"
   (case-insensitive), or if the transcript at `transcript_path` already contains this hook's marker for the item.
   The marker is the `reason`'s first line, `resistance-engine: survivability check (<item>)`. Read at most the last
   2 MB of the transcript. An unreadable transcript counts as not warned.
5. Otherwise print `{"decision": "block", "reason": "<text>"}` and exit 0. The text: the marker line, then "`.review_log.jsonl`
   records <item> as <Class> risk in its last `CODE_REVIEW` entry, and has no `SURVIVABILITY` entry for it. Medium
   and High work runs `resistance-engine:survivability` before it ships: run and log it now, or say in your final
   message why it didn't run." The item is shown as it is only when it matches `ITEM`; otherwise "this item" (A8).

Any exception: no stdout, a one-line note on stderr, exit 0 (A6). A non-zero exit or exit 2 is never used, because
exit 2 at `Stop` blocks.

**What doesn't happen.** No file is written. No turn is held twice for the same item in a session. No turn is held
for Low work, for a branch with no code review since its last commit, or after survivability is logged.

## Acceptance criteria

- AC1: Given a Medium `CODE_REVIEW` entry logged after the last non-log commit and no `SURVIVABILITY` entry for its
  item, when `Stop` fires with `stop_hook_active` false, then stdout is a `block` decision whose `reason` starts with
  the marker line for that item.
- AC2: Given the same log, when `stop_hook_active` is true, then there is no output and exit 0.
- AC3: Given the same log, when `last_assistant_message` mentions survivability, or the transcript already holds the
  marker for that item, then there is no output. A marker for a different item does not silence it.
- AC4: Given a `SURVIVABILITY` entry for the item, or a Low or classless `CODE_REVIEW`, or no `CODE_REVIEW` since the
  last non-log commit, then there is no output.
- AC5: Given no git repository, no log, an unreadable transcript, or a malformed payload, then exit 0, and stdout is
  empty or (unreadable transcript only) the block decision.
- AC6: Given an item id that doesn't match `ITEM`, then the reason says "this item", not the id.
- AC7: `hooks/hooks.json` has one `Stop` entry running the script with `"timeout": 15` behind the `python3` guard.
  Every `PreToolUse` test still passes unchanged.
- AC8 (probe, in the plan): one real `claude -p` run shows whether the transcript holds the `reason`. If it doesn't,
  the plan replaces step 4's transcript check with a marker line under `.git/` keyed by `session_id`, and this spec
  is amended.

<!-- Section 3 (Risk with the CIA threat model, future work) follows after section 2 is approved. -->
