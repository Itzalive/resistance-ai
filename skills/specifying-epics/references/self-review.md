# Specifying-epics self-review

Load this support file only after a written epic spec exists.

## Self-review, in a fork

Start it right after the epic spec is written, while the context is cached: a
conversation fork (the Agent tool with `subagent_type: fork`) with this task:

1. Read `EPIC_REVIEW_MANIFEST.md` and `EPIC_RUBRIC.md` in this directory.
2. If repo-root overlays exist, apply them only where they tighten the defaults.
3. Run every check in the manifest against the epic spec and grade every rubric item.
4. Edit nothing. Return `[EPIC-APPROVED]` or `[EPIC-REJECTED]`, each failed criterion
   and the exact correction.

If forks are unavailable (the call is refused), run the same steps in context.

Log each round, passed or not, before acting on it:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-epics --phase EPIC_REVIEW --round <n> --verdict APPROVED|REJECTED --orchestrator <your model> --reviewer-model <your model> --independence self [--finding <severity>:<kind>:<text> ...]
```

`<skills-dir>` is the plugin's `skills/` folder (two levels above this file). The schema is in `resistance-engine:recording-runs`.

**On rejection:**

- Apply the findings yourself, in the main session.
- Run a post-fix consistency check across every affected section.
- Commit the updated spec before the next round.
  `git commit -m "epic(<epic_id>): r<N> fixes..."`
- If every finding was `minor`, apply them and go on to the audit: the round counts as passed once they're fixed. Log it as `APPROVED` with the minor findings.
- Otherwise re-run the self-review in a new fork. Round 1 checks the whole spec; round 2 and later check the previous round's findings and the sections the fixes touched, not the whole spec again. The independent audit reads it all.
- **Circuit breaker:** after five consecutive failed self-reviews, stop. Output the exact
  rubric failure and ask the owner for product guidance and whether to continue.
- A rejected epic spec does not go on to the handoff (`defining-architecture`).
