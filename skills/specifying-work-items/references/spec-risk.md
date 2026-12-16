# The risk-assessor on a High spec

Loaded at step 11 for a High spec, and when a High spec is amended. Medium specs get no assessor at spec time: their plan still gets one (`writing-plans`).

## After the spec is written

Once `check-spec.py` passes and before the self-review fork, dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus`, or `reviewer_models.high` in `.claude/resistance-engine.json`) with the spec's path, the triage line and the repository path. Its job is to find the risks that should change the intent. For each risk it reports the rule, non-goal, criterion or accepted risk that answers it, or that it is the design's. Then:

- Apply its Low and Medium answers to the spec, and list the Medium ones as *applied unless you object*; a design-level risk goes in `## Known issues` as a `K<n>`, for the plan's assessor, which scores every risk again.
- Write its High risks into the spec as open questions. They go to the owner with the `[SPEC-APPROVED]` request, once the self-review and the audit have checked them. Where controls already in the code with no test answer them, as the closed-risks file's preparatory-test conditions say, offer a preparatory test with that request (`resistance-engine:assessing-risk`, closed risks).
- For each risk the spec counts Closed by a control already in the code, make the mutant yourself and record it in `## Closed risks`, as `assessing-risk` says: the assessor is read-only and only checks that the evidence is there.

The self-review and the audit then read the spec with those answers in it. If a Medium spec's class rises to High during review, run the assessor before the self-review runs again.

## When a High spec is amended

Before the amendment's self-review, run the assessor again, scoped like the amendment's audit: the amended sections and every section that cites a superseded decision id. Its new or changed answers update the spec, and the amendment's audit checks them. A new High risk goes to the owner with the amendment's sign-off request.
