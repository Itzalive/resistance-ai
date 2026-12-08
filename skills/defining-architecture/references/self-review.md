# Defining-architecture self-review

Load at step 7, once step 3 has written the run's files and steps 4 to 6 are approved. `<skills-dir>` in the command below is the plugin's `skills/` folder (two levels above this file).

## Self-review

Run it in a conversation fork (the Agent tool with `subagent_type: fork`) started as soon as this step begins, while the context is cached. The fork edits nothing and returns the verdict and findings; you apply them in the main session. If forks are unavailable (the call is refused), run it in context.

1. Load `ARCH_REVIEW_MANIFEST.md` (it lists the inputs) and `ARCH_RUBRIC.md`.
2. If repo-root overlays exist, apply them only where they tighten the defaults.
3. Run the tools the manifest lists on the written model, and work out the "changed" and "whole" scopes as the manifest says.
4. Grade every rubric item against its scope.
5. Output `[ARCH-REVIEW-PASSED]` or `[ARCH-REVIEW-FAILED]`, with each failed item and the exact correction.

Log every round:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill defining-architecture --phase ARCH_REVIEW --round <n> --verdict APPROVED|REJECTED --orchestrator <model> --reviewer-model <model> --independence self --reason "<reason>" [--finding <severity>:<kind>:<text> ...]
```

The `--reason` starts `epic`, `later-stage: <stage>` or `baseline`. Severities: `critical`, `important`, `minor`. Kinds: the shared ones (`missed-caller`, `weak-test`, `plan-hole`, `spec-hole`, `real-bug`, `slip`, `wording`) and `model-drift` (the model states something the code does not do, or a description states a target as fact), `deps-defect` (the dependency file is wrong or incomplete), `unsourced` (a reason or evidence claim has no source, or its source does not say it). Use `--log <path>` only when the caller names a different review log. A `REJECTED` verdict needs at least one `--finding`.

**On failure:** fix the files, run `change`, `check` and `build` again (`records.md`), and review again from the start. **Circuit breaker:** after 5 consecutive failed self-reviews, stop and report the failing item to the owner.

Once the self-review passes, load `audit.md` for the independent audit.

