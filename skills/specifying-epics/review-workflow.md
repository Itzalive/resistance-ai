# Specifying-Epics Review Workflow

Load this file only after a written epic spec exists.

## Self-review, in a fork

Start it right after the epic spec is written, while the context is cached: a
conversation fork (the Agent tool with `subagent_type: fork`) with this task:

1. Read `EPIC_REVIEW_MANIFEST.md` and `EPIC_RUBRIC.md` in this directory.
2. If repo-root overlays exist, apply them only where they tighten the defaults.
3. Run every check in the manifest against the epic spec and grade every rubric item.
4. Edit nothing. Return `[EPIC-APPROVED]` or `[EPIC-REJECTED]`, each failed criterion
   and the exact correction.

If forks are unavailable (the call is refused), run the same steps in context.

Log each round with the append CLI described in the `resistance-engine:recording-runs` skill:
`--skill specifying-epics --phase EPIC_REVIEW --independence self`, your own model as
`--reviewer-model`, the round number, and one `--finding` per failed criterion.

**On rejection:**

- Apply the findings yourself, in the main session.
- Run a post-fix consistency check across every affected section.
- Commit the updated spec before the next round.
  `git commit -m "epic(<epic_id>): r<N> fixes..."`
- Re-run the full self-review from the beginning.
- **Circuit breaker:** after five consecutive failed self-reviews, stop. Output the exact
  rubric failure and ask the owner for product guidance and whether to continue.
- A rejected epic spec does not go on to the handoff (`defining-architecture`).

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

**Logging:** every round with the append CLI: `--skill specifying-epics --phase
INDEPENDENT_AUDIT`, the verdict, the round number, the auditor's model as
`--reviewer-model`, `--independence fresh-context` (`cross-family` for another model
family), `--risk-class`, and one `--finding` per blocking finding.

**Pass condition:** the auditor returns `[EPIC-APPROVED]`.

**On rejection:**

- Apply the findings in the main session.
- Run a post-fix consistency check across every affected section.
- Commit the updated spec before returning to the self-review.
  `git commit -m "epic(<epic_id>): cr<N> fixes..."`
- Re-run the review from the self-review.
- **Circuit breaker:** after three consecutive failed audits, stop and ask the owner for
  product guidance and whether to continue.
- The epic spec does not go on to the handoff until both reviews pass.

**A higher risk:** when the auditor reports a risk above the recorded class, re-triage,
apply the higher class's gates, and audit again with that class's model.
