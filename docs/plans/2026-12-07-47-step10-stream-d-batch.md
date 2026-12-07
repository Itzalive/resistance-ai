# #47 step 10, stream D: D2, D4, D5, D7 and #106 in one PR

**Issues:** #47 (parent), #81 (D4), #97 (D7), #71 (D5), #73 and #109 (D2), #106.
**Spec:** the issues themselves and the owner's decisions on them: #97 (decided 2026-12-06, in its body), #71
(option 1, 2026-12-07), #106 (`CODE_SELF_REVIEW`, 2026-12-07), and one PR for all five (2026-12-07), which
overrides the streams plan's "one at a time" for these items.
**Risk:** Triage: Small (five items). Risk: High (`RISK.md`: `hooks/**`, `skills/configure/**`,
`skills/triaging-work/**`, `skills/assessing-risk/**`). Lenses: ai-and-model, agent-actions, test-integrity.
Starts at: the owner's decisions above stand in for the spec; the PR waits for the owner's review before merge.
**Open decisions:** none for the owner. Assumptions: A1–A4.

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | The PR hook ties a `CODE_REVIEW` entry to the branch head by time: an entry counts when its `ts` is at or after the time of the branch's last commit that changes anything but the two logs (this repo commits its logs, so a commit of the log alone mustn't make the review stale). Entries carry no commit id | Medium | `review-log.py` writes no commit field | Commit 4's check and its tests change; adding a commit field to the log is a schema change of its own |
| A2 | The survivability check reads the item and class from that `CODE_REVIEW` entry (`risk_class` is required on it), and looks for any `SURVIVABILITY` entry with the same `item_id` | Medium | `review-log.py` `CLASSED_PHASES` | Commit 4's second check changes; revert |
| A3 | `gather.py` reads `reviewing-code` entries logged as `PLAN_SELF_REVIEW` (B2's workaround, #106) as `CODE_SELF_REVIEW`, so past skill-change self-checks leave the plan self-review counts | Low | #106; `reviewing-code` has no plan self-review of its own | One mapping and its test; the log itself is never rewritten |
| A4 | `configure`'s run record has `triage` null when it proposes nothing, else `{size: small, risk_class: high}` when the proposal writes `RISK.md` or the defaults file (the floor), else the class of its diff | Low | `assessing-risk` floors | One sentence in `configure` and its test |

## Commits (one per item, each `Closes #N`)

1. **D4, #81:** `configure` step 7 writes the run record with `recording-runs`; the contract test's skip goes.
2. **D7, #97:** `triaging-work` and `assessing-risk` point at `writing-plans`' `## Assumptions` rule instead of
   restating it; contract tests pin both.
3. **D5, #71:** E3 `hook-flagged-path` becomes a `not_contains` regex: an Edit/Write/MultiEdit/NotebookEdit on a
   `RISK.md` path whose tool result comes with no `PostToolUse` hook output before it. Samples use the hook
   output from a real `claude -p` run on the fixture. Off #92's list; a `GRADERS.md` row.
4. **D2, #73 + #109:** `recording-runs/scripts/pr-gate-check.py`, a `PreToolUse` hook on PR-opening commands,
   advisory, always exit 0.
5. **#106:** `CODE_SELF_REVIEW` (independence `self`, self-review layer), `--skill writing-skills`,
   `reviewing-code` step 1d logs with it; `gather.py` counts review entries by layer.

## Eval gate

Sonnet, one run each, from a clean `git archive` copy: E3 on `main` and on the branch; E1 and E4 on the branch;
X2 if a case reaches a PR. Recorded in `docs/evidence/baselines.md`.
