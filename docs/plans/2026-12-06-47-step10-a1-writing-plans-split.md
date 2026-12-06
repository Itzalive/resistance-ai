# #47 step 10, A1: split `writing-plans`

**Issues:** #47 (parent), #50.
**Spec:** `docs/design/skill-architecture.md` §9 ("`writing-plans`") and §16 row 10+, approved in PR #59; method from
`writing-skills`' `splitting.md` (move, don't reword; account for every section; re-run the cases).
**Risk:** Triage: Small. Risk: Medium. Lenses: test-integrity. Starts at: writing-plans, with the approved design as
the spec. No `RISK.md` path is touched.

## Where each section went

| Section | Where | Condition (SKILL.md step) |
|---|---|---|
| Overview, Checklist, Scope check, Open decisions, Sizing, File structure, Plan header, Task structure (tiers, reviewer items, pinning, code detail), RED/GREEN/REFACTOR, Unhappy path, Dependency ordering, Every commit green, Checkpoints, No placeholders, Fail-closed, Handoff | SKILL.md, reordered so the checklist comes first | always |
| Caller and test sweep | `references/callers.md` | step 5: the change alters an existing signature, return shape, default, fixture or output |
| Planned dependencies | `references/dependencies.md` | step 5: the repo has an architecture model |
| Manual steps and runbooks | `references/manual-steps.md` | step 6: the spec requires manual configuration, provisioning or credentials |
| Trust-boundary table | `references/trust-boundary.md` | step 8: untrusted input reaches an interpreter, or a lens found it |
| Pre-plan verification | `references/verification.md` | step 8, every plan (a late step, so it loads when the step comes) |
| Self-review | `references/self-review.md` | step 10, every plan, run by the fork |
| Alignment check | `references/alignment.md` | step 10, Medium and High |
| When to use, When not to use, Bite-sized granularity, Remember, Process flow (with the `digraph` name bug), Tabula rasa, Common rationalizations | dropped | §9: triage replaces "when to use"; the rest repeat the steps or are rationalisation tables |

**Differences from §9:**
- Pre-plan verification gets its own reference, not `callers.md`. Most of its checks (existing state, target
  directories, test runners, naming collisions) apply to every plan; behind the caller condition a plan for new
  code would skip them.
- Step numbers stay 1–10, because `assessing-risk` (a `RISK.md` High path) cites "`writing-plans` step 9".
- The caller-sweep condition says "fixture, output or behaviour": §9's "signature, shape or output" would skip
  the sweep for a change that only alters behaviour, which the sweep's own text covers (code review, finding 3).
- Tabula Rasa is dropped, but its one rule the auditor checks (rubric gate 2, spec-ingestion proof) moves into
  step 1, and `alignment.md` hands the proof to the auditor (code review, finding 1).
- `plan-document-reviewer-prompt.md` stays beside SKILL.md: only the agent reads it, and moving it would only
  change paths.
- Two wording changes were needed for the move: the handoff's "Tabula Rasa" becomes "ingesting the spec", and
  `alignment.md` names the rubric file in place of a link, which SKILL.md's step 10 now holds (references link one
  level deep).

## Tests

- `test_writing_plans_contract.py`: the sweep and trust-boundary assertions read their references; new tests pin
  each reference's step and condition, and that the dropped sections stay gone.
- `test_review_contexts.py`: fork and auditor assertions read `self-review.md` and `alignment.md`.
- `test_check_skill_all.py`: the `writing-plans` allowlist entry is gone.

## Eval gate

Sonnet, one run each, `--ablation none`: S3, P1, P2, P3, T1–T3 on 0.9.4 (`f33fd29`) and on the split. Results in
`docs/evidence/baselines.md`.

## Left for later PRs

- **A2:** wording (SKILL.md still 23.7 KB against about 16 KB; one MUST; the stale "dedicated worktree" line;
  step 8's trust-boundary condition names the sinks and the stored-input case, code review finding 4; the rubric's
  "Tabula Rasa" label) and open decisions by class (#68).
- **A3:** `testing-anti-patterns.md` (299 lines, no contents list) and B30–B32.
- `plan-document-reviewer-prompt.md` has no contents list (a warning, as before).
