# Specifying-epics independent audit

Load this support file once the self-review passes. `<skills-dir>` in the command below is the plugin's `skills/` folder (two levels above this file).

## Independent audit

After the epic spec passes self-review, dispatch the `resistance-engine:auditor` agent
with the Agent tool, setting `model` from the recorded class: `sonnet` for Low and
Medium, `opus` for High, unless `.claude/resistance-engine.json` sets `reviewer_models`
for the class (`resistance-engine:triaging-work`, "Reviewer models"). It must not be you
or a subagent that helped draft or fix the epic, and it never gets this conversation or
your drafting notes.

The auditor receives only:

- the epic title and description;
- the epic spec's path;
- `EPIC_REVIEW_MANIFEST.md` and `EPIC_RUBRIC.md` (their paths in this directory);
- the triage line, and the verdict tokens `[EPIC-APPROVED]` / `[EPIC-REJECTED]`.

**Same auditor across rounds:** round 2 and later go back to the same auditor (resume or
message it) with the spec diff and your response to each finding. Start a new one only
after a rewrite of the epic spec, or when the class changes.

**Logging:** every round, passed or not, before acting on it:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-epics --phase INDEPENDENT_AUDIT --round <n> --verdict APPROVED|REJECTED --orchestrator <your model> --reviewer-model <auditor model> --independence fresh-context --risk-class low|medium|high [--finding <severity>:<kind>:<text> ...]
```

**Pass condition:** the auditor returns `[EPIC-APPROVED]`.

**On rejection:**

- Apply the findings in the main session.
- Run a post-fix consistency check across every affected section.
- Commit the updated spec before returning to the self-review.
  `git commit -m "epic(<epic_id>): cr<N> fixes..."`
- Re-run the review from the self-review.
- **Circuit breaker:** after three consecutive failed audits, log the third round, then stop
  and ask the owner for product guidance and whether to continue. Stopping is acting on the
  round, so its log entry comes first: without it the owner can't see the run was audited.
- The epic spec does not go on to the handoff until both reviews pass.

**A higher risk:** when the auditor reports a risk above the recorded class, re-triage,
apply the higher class's gates, and audit again with that class's model.
