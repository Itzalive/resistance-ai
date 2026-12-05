# Specifying-work-items review workflow

Load this support file only after a written spec exists. Every Medium and High spec gets both reviews: a self-review first, because it is cheap, then an independent audit, because the self-review shares the author's blind spots. Which model audits follows the recorded class (`resistance-engine:triaging-work`, "Reviewer models").

## Self-review, in a fork

Start it right after the spec is written, while the context is cached: a conversation fork (the Agent tool with `subagent_type: fork`) with this task:

1. Read `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` in this directory.
2. If repo-root overlays exist, apply them only where they tighten the defaults.
3. Run every check in the manifest against the spec and grade every rubric item.
4. Edit nothing. Return `[SPEC-APPROVED]` or `[SPEC-REJECTED]`, each failed criterion and the exact correction.

If forks are unavailable (the call is refused), run the same steps in context.

Log each round, passed or not, before acting on it:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-work-items --phase SPEC_REVIEW --round <n> --verdict APPROVED|REJECTED --orchestrator <your model> --reviewer-model <your model> --independence self [--finding <severity>:<kind>:<text> ...]
```

`<skills-dir>` is the plugin's `skills/` folder (the parent of this file's folder). The schema and finding kinds are in `resistance-engine:recording-runs`.

**On rejection:**

- Apply the findings yourself, in the main session.
- Run a post-fix consistency check across every affected section.
- Commit the updated spec before the next round.
  `git commit -m "spec(<work_item_id>): r<N> fixes..."`
- If every finding was `minor`, apply them and go on to the audit: the round counts as passed once they're fixed. Log it as `APPROVED` with the minor findings.
- Otherwise re-run the self-review in a new fork. Round 1 checks the whole spec; round 2 and later check the previous round's findings and the sections the fixes touched, not the whole spec again. The independent audit reads it all.
- **Circuit breaker:** after five consecutive failed self-reviews, stop. Output the
  exact rubric failure and ask the owner for guidance and whether to continue.
- A rejected spec does not go on to plan writing.

## Independent audit

After the spec passes self-review, dispatch the `resistance-engine:auditor` agent with the Agent tool, setting `model` from the recorded class: `sonnet` for Medium, `opus` for High, unless `.claude/resistance-engine.json` sets `reviewer_models` for the class. It must not be you or a subagent that helped draft or fix the spec, and it never gets this conversation or your drafting notes.

The auditor receives only:

- the issue title and description;
- the spec's path;
- the grounding report from repository-grounded verification (`SKILL.md`), as the spec's evidence;
- the git diff or file paths of any repository changes the spec depends on;
- `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` (their paths in this directory);
- the triage line, and the verdict tokens `[SPEC-APPROVED]` / `[SPEC-REJECTED]`.

**Scratch work:** the audit is read-only and builds nothing the spec describes.

**Same auditor across rounds:** round 2 and later go back to the same auditor (resume or message it) with the spec diff and your response to each finding. Start a new one only after a rewrite of the spec, or when the class changes.

**Logging:** every round, passed or not, before acting on it:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-work-items --phase INDEPENDENT_AUDIT --round <n> --verdict APPROVED|REJECTED --orchestrator <your model> --reviewer-model <auditor model> --independence fresh-context --risk-class medium|high [--finding <severity>:<kind>:<text> ...]
```

`--risk-class` is the class the audit ran at; use `cross-family` when the auditor is from another model family.

**Pass condition:** the auditor returns `[SPEC-APPROVED]`.

**On rejection:**

- Apply the findings in the main session.
- Run a post-fix consistency check across every affected section.
- Commit the updated spec before returning to the self-review.
  `git commit -m "spec(<work_item_id>): cr<N> fixes..."`
- Re-run the review from the self-review.
- **Circuit breaker:** after three consecutive failed audits, stop and hand back to the
  owner: the open High questions, if any, for them to answer; the unresolved findings
  with the exact rubric failure; and whether to continue. Their answers often settle
  what the audits kept finding.
- The spec does not go on to plan writing until both reviews pass.

## When the class rises to High

The auditor reports `Risk: higher` with its evidence, or you find a High risk yourself (grounding, a `RISK.md` path, a floor). Either way, the review goes on at High; it doesn't stop at the first High question:

1. Re-triage: update the triage line in the spec header to High, citing the evidence (the `RISK.md` area or the floor).
2. Write the High questions into the spec as open questions, with the threat model the lenses call for.
3. Run the self-review again, then a new audit on `opus` (`--risk-class high`), on the spec with those questions still open. An audit changes nothing irreversible, so it doesn't wait for the owner, and the owner then answers against an audited spec.
4. Hand back with the High questions and the audit verdict. The spec waits for the owner's answers and `[SPEC-APPROVED]`; answers that change the spec go back through both reviews.

## Before handing back

`.review_log.jsonl` has a `SPEC_REVIEW` entry and an `INDEPENDENT_AUDIT` entry for every round that ran. Write any that are missing before the final message.
