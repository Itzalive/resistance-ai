# Specifying-features independent audit

Load this support file once the self-review passes. `<skills-dir>` in the command below is the plugin's `skills/` folder (two levels above this file).

## Independent audit

After self-review passes, a reviewer with fresh context and no stake in the draft audits it.

Dispatch the `resistance-engine:auditor` agent with the Agent tool, setting `model` from the recorded class: `sonnet` for Low and Medium, `opus` for High, unless `.claude/resistance-engine.json` sets `reviewer_models` for the class (`resistance-engine:triaging-work`, "Reviewer models"). Give it the verdict tokens `[FEATURE-REVIEW-PASSED]` / `[FEATURE-REVIEW-FAILED]`. When it reports a risk above the recorded class, re-triage, apply the higher class's gates, and audit again with that class's model.

The reviewer receives only:
- the inputs the manifest lists;
- `FEATURE_REVIEW_MANIFEST.md` and `FEATURE_RUBRIC.md`.

Never give it this conversation or your drafting notes. Round 2 and later go back to the same reviewer, with the diff and your answer to each finding.

Log every round:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-features --phase INDEPENDENT_AUDIT --round <n> --verdict APPROVED|REJECTED --orchestrator <model> --reviewer-model <reviewer model> --independence fresh-context --risk-class <low|medium|high> --reason "<reason>" [--finding <severity>:<kind>:<text> ...]
```

Use `--independence cross-family` when the reviewer is from another model family.

**Circuit breaker:** after 3 consecutive failed audits, stop and ask the owner how to continue.

## Owner approval

Once the audit passes, present the owner with, in this order:
- their decisions: the questions only they can answer, each with what changes at each answer;
- the feature ACs and the shard map;
- the delta's quoted output and the decision on each item;
- the cost estimate and what it was fitted from;
- **Applied unless you object**: every other answer once, one line each, with the default applied;
- both review verdicts.

Ask for `[FEATURE-APPROVED]`. Only the owner gives it. The run is not finished until they do. If the owner asks for changes, make them and go back through self-review and the audit.

## After approval

1. On the feature map, set this feature's state to `specified` and record its question answers. Skip this for a one-feature epic, which has no map.
2. Append one note to the feature's work item (the epic's, for a one-feature epic). The note is append-only; never edit or delete an earlier one. It records the shard map, the shard 0 decisions, the eval run, and the next stage (the handoff in `SKILL.md`).

Use the place the caller names when it names one, for example a file instead of the tracker.
