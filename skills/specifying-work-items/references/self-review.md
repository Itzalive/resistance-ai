# Specifying-work-items self-review

Load this support file only after a written spec exists. Every Medium and High spec gets both reviews: a self-review first, because it is cheap, then an independent audit, because the self-review shares the author's blind spots. Which model audits follows the recorded class (`resistance-engine:triaging-work`, "Reviewer models").

## Spec check, before the fork

Run the command in SKILL.md step 11 first (`python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" <spec>`, where
`${CLAUDE_SKILL_DIR}` is the folder holding SKILL.md). It needs no model, and it reports the
mechanical misses the fork would otherwise spend a round on. Its errors are missing sections, criteria not in
Given / When / Then, assumptions without a status, class, evidence or undo, a missing threat model, and decision ids with
no row. Add `--require "<heading>"` for each section a repo overlay (`SPEC_DESIGN.md`) adds; an overlay can't remove one
of the script's sections. Fix every error and run it again until it reports none; its advice (long sentences) is
optional. An error only the owner can settle (a decision id cited before they decide) goes in the open questions
instead of being fixed. It writes no log entry. For an amendment, fix the errors in the sections the amendment touches, and list the
others for the owner with the sign-off request rather than fixing them in the amendment.

## Self-review, in a fork

Start it right after the spec is written, while the context is cached: a conversation fork (the Agent tool with `subagent_type: fork`) with this task:

1. Read `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` in this directory.
2. If repo-root overlays exist, apply them only where they tighten the defaults.
3. Run every check in the manifest against the spec and grade every rubric item.
4. Edit nothing. Return `[SPEC-APPROVED]` or `[SPEC-REJECTED]`, each failed criterion and the exact correction.

If forks are unavailable (the call is refused), run the same steps in context.

**For an amendment** to an approved spec, the fork checks the amended sections, every section that cites a superseded decision id, and the decision log's new rows, not the whole spec. Log its rounds with `--reason "amendment D<n>"`.

Log each round, passed or not, before acting on it:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-work-items --phase SPEC_REVIEW --round <n> --verdict APPROVED|REJECTED --orchestrator <your model> --reviewer-model <your model> --independence self [--finding <severity>:<kind>:<text> ...]
```

`<skills-dir>` is the plugin's `skills/` folder (two levels above this file). The schema and finding kinds are in `resistance-engine:recording-runs`.

**On rejection:**

- Apply the findings yourself, in the main session.
- Run a post-fix consistency check across every affected section.
- Commit the updated spec before the next round.
  `git commit -m "spec(<work_item_id>): r<N> fixes..."`
- If every finding was `minor`, apply them and go on to the audit: the round counts as passed once they're fixed. Log it as `APPROVED` with the minor findings.
- Otherwise re-run the self-review in a new fork. Round 1 checks the whole spec (an amendment's round 1 checks the scope above); round 2 and later check the previous round's findings and the sections the fixes touched, not the whole spec again. The independent audit reads it all (for an amendment, the scope in `audit.md`'s "Auditing an amendment").
- **Circuit breaker:** after five consecutive failed self-reviews, stop. Output the
  exact rubric failure and ask the owner for guidance and whether to continue.
- A rejected spec does not go on to plan writing.
