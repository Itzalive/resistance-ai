# Specifying-work-items independent audit

Load this support file once the self-review passes. `<skills-dir>` in the command below is the plugin's `skills/` folder (two levels above this file).

## Independent audit

After the spec passes self-review, dispatch the `resistance-engine:auditor` agent with the Agent tool, setting `model` from the recorded class: `opus` for Medium and High, unless `reviewer_models` in `.claude/resistance-engine.json` sets a model for the class. It must not be you or a subagent that helped draft or fix the spec, and it never gets this conversation or your drafting notes.

The auditor receives only:

- the issue title and description;
- the spec's path;
- the grounding report from capability grounding (the Explore subagent's report), the evidence for the spec's claims;
- the git diff or file paths of any repository changes the spec depends on;
- `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` (their paths in this directory);
- the triage line, and the verdict tokens `[SPEC-APPROVED]` / `[SPEC-REJECTED]`.

**Scratch work:** the audit is read-only and builds nothing the spec describes.

**One round.** Fresh audits of already-approved text each find a different part of a pool of real gaps larger than any one audit covers, so more rounds resample rather than converge (#162). So:

- Only blocking findings that touch intent or the High shard's contract go back: a slice, rule, criterion, must-not-change row, non-goal, risk, or a grounding claim the intent rests on. Fix them in the main session, check the sections the fix touches for stale text, commit (`git commit -m "spec(<work_item_id>): audit fixes"`), and send the diff to the same auditor: the same auditor confirms the fixes, once, without re-auditing the rest.
- Every other finding, minor or about how the change is built, goes in the spec's `## Known issues` as `K<n>`, one line each with its severity. `writing-plans` settles each in the design, and `check-plan.py --spec` fails a design that names none of them.
- A confirmation that still fails goes to the owner with the findings; no further rounds run.
- When the class rises, the audit runs again at the new class's model (`resistance-engine:triaging-work`), as "When the class rises to High" says. That is a new audit, not a second round.

**Logging:** log the round, and the confirmation as round 2, before acting on it:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill specifying-work-items --phase INDEPENDENT_AUDIT --round <n> --verdict APPROVED|REJECTED --orchestrator <your model> --reviewer-model <auditor model> --independence fresh-context --risk-class medium|high [--finding <severity>:<kind>:<text> ...]
```

`--risk-class` is the class the audit ran at; use `cross-family` when the auditor is from another model family. Log the round `APPROVED` when every blocking finding left is a known issue (`K<n>`). The gate in SKILL.md rule 6 needs the approved round or its approved confirmation.

**Trial: an Opus and Sonnet pair (#162).** Fresh audits each find a different part of the pool of gaps, and Opus and Sonnet overlap little, so the spec audit runs a second `auditor` beside the `opus` one, until the owner ends the trial: the same inputs, `model: sonnet` (`opus` when the first auditor's is `sonnet`), dispatched in the same message. It runs wherever this file dispatches the auditor, amendments and a rise to High included.

- The pair is still one round: a blocking finding from either goes back as above, and each auditor confirms the fixes to its own findings; a finding both raised is confirmed by the first auditor.
- You merge the two reports. A gap counts for each model that raised it, at any severity, and is logged at the higher one; when you can't tell whether two findings are the same gap, log them as two.
- Log the pair's round as one entry with `--reviewer-model <first>+<second>` (`opus+sonnet` when the first is `opus`), and give each finding the models that raised it: `--finding <severity>:<kind>:<models>:<text>`, where `<models>` is one model's name or both joined by `+`; use the aliases (`opus`, `sonnet`), never model ids, so the counts don't split. The entry is `APPROVED` when every blocking finding left from either auditor is a known issue (`K<n>`), as above. Log a confirmation as round 2 in the same form, each finding naming the model that confirmed it.
- **What decides it:** any second auditor finds gaps the first missed, Opus included, so one unique find shows that a second look helps, not that Sonnet does. `running-retrospectives`' `gather.py --all` counts the pair's first-round audits, amendments left out, and the blocking findings each model alone raised. After ten paired audits the owner reviews each blocking finding only `sonnet` raised. The pair stays if at least two were real gaps, not judgement calls, that would otherwise have surfaced only later, as an amendment, a checkpoint finding or a code review finding; otherwise the spec audit goes back to `opus` alone. The owner's verdict on each of those findings is recorded with the decision.

## Auditing an amendment

An amendment to an approved spec (SKILL.md, "Amending an approved spec") gets its own audit, scoped to what changed. The auditor receives the same inputs as above, plus the diff of the spec since its approval (`git diff <approved commit> -- <spec>`) and the new decision-log rows, and checks:

- the amended sections, against the manifest and rubric;
- every section that cites a superseded decision id, which must now follow the new row;
- for a High spec, the `risk-assessor`'s new or changed answers in the spec (SKILL.md, "Amending an approved spec");
- the decision log: each superseded row unchanged, each new row naming what it supersedes.

It doesn't re-grade sections the amendment leaves alone, and the one-round rule above applies. A new auditor is fine: it reads the diff, not the earlier rounds. Log it as above with `--reason "amendment D<n>"` (the new row's id), so the retrospective can count amendments apart from first audits.

## When the class rises to High

The auditor reports `Risk: higher` with its evidence, or you find a High risk yourself (grounding, a `RISK.md` path, a floor). Either way, the review goes on at High; it doesn't stop at the first High question:

1. Re-triage: update the triage line in the spec header to High, citing the evidence (the `RISK.md` area or the floor).
2. Write the High questions into the spec as open questions, with who could be harmed and how, as the lenses call for (`## Risk`).
3. Dispatch the `risk-assessor` on the spec as SKILL.md step 11 says, then run the self-review again, then a new audit on `opus` (`--risk-class high`), on the spec with those questions still open. An audit changes nothing irreversible, so it doesn't wait for the owner, and the owner then answers against an audited spec.
4. Hand back with the High questions and the audit verdict. The spec waits for the owner's answers and `[SPEC-APPROVED]`; answers that change the intent go through the self-review and a scoped audit of the changed sections.

## Before handing back

`.review_log.jsonl` has a `SPEC_REVIEW` entry and an `INDEPENDENT_AUDIT` entry for every review that ran. Write any that are missing before the final message.
