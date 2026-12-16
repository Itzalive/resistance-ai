# Specifying-work-items self-review

Load this support file only after a written spec exists. Every Medium and High spec gets both reviews: a self-review first, because it is cheap, then an independent audit, because the self-review shares the author's blind spots. Which model audits follows the recorded class (`resistance-engine:triaging-work`, "Reviewer models").

## Spec check, before the fork

Run the command in SKILL.md step 11 first (`python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" <spec>`, where
`${CLAUDE_SKILL_DIR}` is the folder holding SKILL.md). It needs no model, and it reports the mechanical misses the
fork would otherwise spend its pass on (its docstring lists them). Add `--require "<heading>"` for each section a repo
overlay (`SPEC_DESIGN.md`) adds; an overlay can't remove one of the script's sections. Fix every error and run it again until it reports none; its advice (long sentences) is
optional. An error only the owner can settle (a decision id cited before they decide) goes in the open questions
instead of being fixed. It writes no log entry. For an amendment, fix the errors in the sections the amendment touches, and list the
others for the owner with the sign-off request rather than fixing them in the amendment.

## Self-review, in a fork

One pass, started right after the spec is written, while the context is cached: a conversation fork (the Agent tool with `subagent_type: fork`) with this task:

1. Read `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` in this directory, and apply repo-root overlays only where they tighten the defaults.
2. Grade every rubric item against the spec, as the manifest says.
3. Edit nothing. Return `[SPEC-APPROVED]` or `[SPEC-REJECTED]`, each failed item with the exact correction, and the findings for the design separately.

If forks are unavailable (the call is refused), run the same steps in context.

**For an amendment** to an approved spec, the fork checks the amended sections, every section that cites a superseded decision id, and the decision log's new rows, not the whole spec. Log it with `--reason "amendment D<n>"`.

Log the pass before acting on it:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-work-items --phase SPEC_REVIEW --round 1 --verdict APPROVED|REJECTED --orchestrator <your model> --reviewer-model <your model> --independence self [--finding <severity>:<kind>:<text> ...]
```

`<skills-dir>` is the plugin's `skills/` folder (two levels above this file). The schema and finding kinds are in `resistance-engine:recording-runs`.

Then apply its intent findings yourself, in the main session, check every section the fix touches for stale text, commit the spec (`git commit -m "spec(<work_item_id>): self-review fixes"`), and go on to the audit. Don't loop: a second pass resamples, it doesn't converge. Findings for the design go in `## Known issues` (`audit.md`).
