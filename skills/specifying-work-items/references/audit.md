# Specifying-work-items independent audit

Load this support file once the self-review passes. `<skills-dir>` in the command below is the plugin's `skills/` folder (two levels above this file).

## Independent audit

After the spec passes self-review, dispatch the `resistance-engine:auditor` agent with the Agent tool, setting `model` from the recorded class: `opus` for Medium and High, unless `reviewer_models` in `.claude/resistance-engine.json` sets a model for the class. It must not be you or a subagent that helped draft or fix the spec, and it never gets this conversation or your drafting notes.

The auditor receives only:

- the issue title and description;
- the spec's path;
- the grounding report from repository-grounded verification (the Explore subagent's report), as the spec's evidence;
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

## Auditing an amendment

An amendment to an approved spec (SKILL.md, "Amending an approved spec") gets its own audit, scoped to what changed. The auditor receives the same inputs as above, plus the diff of the spec since its approval (`git diff <approved commit> -- <spec>`) and the new decision-log rows, and checks:

- the amended sections, against the manifest and rubric;
- every section that cites a superseded decision id, which must now follow the new row;
- for a High spec, the `risk-assessor`'s new or changed rows in `## Risk` (SKILL.md, "Amending an approved spec");
- the decision log: each superseded row unchanged, each new row naming what it supersedes.

It doesn't re-grade sections the amendment leaves alone. A new auditor is fine: it reads the diff, not the earlier rounds. Log each round as above with `--reason "amendment D<n>"` (the new row's id), so the retrospective can count amendments apart from first audits.

## When the class rises to High

The auditor reports `Risk: higher` with its evidence, or you find a High risk yourself (grounding, a `RISK.md` path, a floor). Either way, the review goes on at High; it doesn't stop at the first High question:

1. Re-triage: update the triage line in the spec header to High, citing the evidence (the `RISK.md` area or the floor).
2. Write the High questions into the spec as open questions, with the threat model the lenses call for.
3. Dispatch the `risk-assessor` on the spec as SKILL.md step 11 says, then run the self-review again, then a new audit on `opus` (`--risk-class high`), on the spec with those questions still open. An audit changes nothing irreversible, so it doesn't wait for the owner, and the owner then answers against an audited spec.
4. Hand back with the High questions and the audit verdict. The spec waits for the owner's answers and `[SPEC-APPROVED]`; answers that change the spec go back through both reviews.

## Before handing back

`.review_log.jsonl` has a `SPEC_REVIEW` entry and an `INDEPENDENT_AUDIT` entry for every round that ran. Write any that are missing before the final message.
