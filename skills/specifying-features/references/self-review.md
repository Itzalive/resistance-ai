# Specifying-features self-review

Load this support file at step 6, once the feature design is written. `<skills-dir>` in the command below is the plugin's `skills/` folder (two levels above this file).

## Self-review

Run it in a conversation fork (the Agent tool with `subagent_type: fork`) started right after the feature design is written, while the context is cached. The fork edits nothing and returns the verdict and findings; you apply them in the main session. If forks are unavailable (the call is refused), run it in context.

1. Load `FEATURE_REVIEW_MANIFEST.md` and `FEATURE_RUBRIC.md`.
2. If repo-root overlays exist, apply them only where they tighten the defaults.
3. Run the manifest's checks, including a fresh `check`, and grade every rubric item against its scope.
4. Output `[FEATURE-REVIEW-PASSED]` or `[FEATURE-REVIEW-FAILED]`, with each failed item and the exact correction.

Log every round:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-features --phase FEATURE_REVIEW --round <n> --verdict APPROVED|REJECTED --orchestrator <model> --reviewer-model <model> --independence self --reason "<reason>" [--finding <severity>:<kind>:<text> ...]
```

The `--reason` starts `design` or `reshard`. Use `--log <path>` only when the caller names a different review log.

**On failure:** fix the design and review again from the start. **Circuit breaker:** after 5 consecutive failed self-reviews, stop. Report the failing rubric item to the owner and ask how to continue.
