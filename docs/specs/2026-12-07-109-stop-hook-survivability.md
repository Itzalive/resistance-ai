# Spec: warn at the end of a turn when Medium or High work has no survivability (#109)

Triage: Small. Risk: High (`RISK.md`: `hooks/**`). Lenses: ai-and-model, agent-actions. Starts at: specifying-work-items.

**Status:** draft, section 1 of 3 (Assumptions surface) for the owner's approval. The owner delegated the decision on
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

<!-- Sections 2 (main body: trigger, mechanics, AC) and 3 (Risk with the CIA threat model, future work) follow after section 1 is approved. -->
