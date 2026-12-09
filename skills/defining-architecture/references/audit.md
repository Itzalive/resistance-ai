# Defining-architecture independent audit

Load once the self-review passes (step 7). `<skills-dir>` is the plugin's `skills/` folder (two levels above this file).

## Independent audit

After self-review passes, a reviewer with fresh context and no stake in the draft audits it.

Dispatch the `resistance-engine:auditor` agent with the Agent tool, setting `model` from the recorded class: `sonnet` for Low and Medium, `opus` for High, unless `.claude/resistance-engine.json` sets `reviewer_models` for the class (`resistance-engine:triaging-work`, "Reviewer models"). Give it the verdict tokens `[ARCH-REVIEW-PASSED]` / `[ARCH-REVIEW-FAILED]`. When it reports a risk above the recorded class, re-triage, apply the higher class's gates, and audit again with that class's model.

It receives only the inputs `ARCH_REVIEW_MANIFEST.md` lists, `tools.md` (to rerun `check`, `cycles`, `change --compare` and `architecture-docs check`), the overlay, `ARCH_REVIEW_MANIFEST.md` and `ARCH_RUBRIC.md`; never this conversation or your notes. Round 2 and later go back to the same reviewer with the diff and your answer to each finding.

**The auditor checks the dependency file by a second method.** It scans the source for imports by its own search over import statements, independent of the `deps-command`, and compares the module edges it finds inside the coverage with the dependency file. An edge it finds that the file lacks is a `deps-defect` finding and fails the audit. Its report names the search it used and how many module edges it compared.

**A `deps-defect` stops the run.** Report the missing edges to the owner with a recommended fix to the `deps-command`; the owner, or a work item, makes it, since this skill changes no file outside the model folder. Then resume at step 2, keeping the before copy.

Log every round (`--independence cross-family` instead for a reviewer of another model family; the `--reason`, severities and kinds are as in `self-review.md`):

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill defining-architecture --phase INDEPENDENT_AUDIT --round <n> --verdict APPROVED|REJECTED --orchestrator <model> --reviewer-model <model> --independence fresh-context --risk-class <class> --reason "<reason>" [--finding <severity>:<kind>:<text> ...]
```

**Circuit breaker:** after 3 consecutive failed audits, stop and ask the owner.

## Owner approval

Once the audit passes, show the owner the documents `amendment.md` lists, with both review verdicts, and ask for `[ARCH-APPROVED]`. Only the owner gives it; the run is not finished until they do. If the owner asks for changes, make them and go back through self-review and the audit. After approval, finish the change file as `records.md` says.

## Work-item note

After `[ARCH-APPROVED]`, append one note to the triggering work item (the epic, or the stage's work item), or to the place the caller names. It is append-only. It records what the run changed, the change id, the `check` summary line, and the next stage (`SKILL.md`, Handoff). A baseline run's note comes before its decided-targets question (`baseline-run.md`).
