# Planning-features self-review

Load this support file at step 6, once the map is written. `<skills-dir>` in the command below is the plugin's `skills/` folder (two levels above this file).

## Self-review

Run it in a conversation fork (the Agent tool with `subagent_type: fork`) started right after the map is written, while the context is cached. The fork edits nothing and returns the verdict and findings; you apply them in the main session. If forks are unavailable (the call is refused), run it in context.

1. Load `FEATURES_REVIEW_MANIFEST.md` and `FEATURES_RUBRIC.md`.
2. If repo-root overlays exist, apply them only where they tighten the defaults.
3. Run the manifest's checks and grade every rubric item against its scope.
4. Output `[FEATURES-REVIEW-PASSED]` or `[FEATURES-REVIEW-FAILED]`, with each failed item and the exact correction.

Log every round:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill planning-features --phase FEATURES_PLAN_REVIEW --round <n> --verdict APPROVED|REJECTED --orchestrator <model> --reviewer-model <model> --independence self --reason "<reason>" [--finding <severity>:<kind>:<text> ...]
```

The `--reason` starts `planning` or `re-plan`. Use `--log <path>` only when the caller names a different review log.

**On failure:** fix the map and review again from the start. **Circuit breaker:** after 5 consecutive failed self-reviews, stop. Report the failing rubric item to the owner and ask how to continue.
