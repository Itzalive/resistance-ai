# #47 step 7: review contexts (0.9.2)

**Issues:** #47 (parent), #62, #10 (grounding only).
**Spec:** `docs/design/skill-architecture.md` §5 (plugin agents), §7 (contexts), §10 (gate table), approved in PR #59.
**Triage:** Work item. Risk: High (external contracts: which reviews run at which class; agent-actions). Lenses: external-contracts, test-integrity. Starts at: writing-plans, with the approved design as the spec.

## Owner decisions (2026-12-05)

- **#10 scope:** grounding only. An Explore subagent does the repository checks and returns evidence; the spec keeps it in its evidence section; the auditor still checks it exactly. #10 Part B (looser audit) stays a trial under #10.
- **Low epics, architecture runs and feature maps** keep their audit, on Sonnet. Only work-item specs follow "Low: no spec".
- **This session** goes through evals and the PR.

## Reviewer model by class (one rule, in `triaging-work`)

| Review | Low | Medium | High |
|---|---|---|---|
| Spec audit (`auditor`) | no spec | `sonnet` | `opus` |
| Epic, architecture, feature-map and feature audit (`auditor`) | `sonnet` | `sonnet` | `opus` |
| Plan: risk register (`risk-assessor`) and alignment (`auditor`) | not run; self-review only | `sonnet` | `opus` |
| Code review (`code-reviewer`) | `opus` | `opus` | `opus` |

`.claude/resistance-engine.json` `reviewer_models.<class>` replaces the audit model for that class (configure may only raise it). Aliases only, never model IDs.

## Tasks

1. **Agents.** `agents/auditor.md` and `agents/risk-assessor.md` (read-only tools: Read, Grep, Glob, Bash for read-only commands, Skill for the risk-assessor). `code-reviewer`: `model: opus`. Descriptions short enough that E8 stays under 3,000 characters.
2. **Log schema.** `review-log.py append --risk-class low|medium|high`, required for `INDEPENDENT_AUDIT`, `PLAN_REVIEW` and `CODE_REVIEW`; stored as `risk_class`. `recording-runs` documents it. Tests in `test_review_log_cli.py`.
3. **`triaging-work`.** Gate table: spec review Medium = forked self-review + Sonnet audit; plan review row; code review on Opus. "Reviewer models" section with the table above and the defaults-file override.
4. **Five review workflows** (spec, epic, architecture, features plan, feature): self-review in a conversation fork (fallback in context), then the `auditor` agent with the class's model, `--risk-class` logged. Spec: Medium audited; a Medium audit that finds a High risk re-triages, asks the owner and re-audits on Opus. `spec-document-reviewer-prompt.md` folded into `auditor.md` and deleted.
5. **Grounding.** `specifying-work-items`' repository-grounded verification runs in an Explore subagent with the checklist as its brief; the main session writes the evidence section from its report and passes it to the auditor.
6. **`writing-plans`.** Step 9 dispatches `risk-assessor` (Medium/High); alignment check dispatches `auditor` with `plan-document-reviewer-prompt.md` as its rubric (Medium/High); self-review in a fork; Low plans get self-review only. `assessor-prompt.md` folded into `risk-assessor.md` and deleted. The dead `alignment-check-evidence.md` link (moved in step 2) becomes an inline list.
7. **`reviewing-code`.** Fork self-check of the diff, then `code-reviewer` on Opus for every class; log `--risk-class`.
8. **`design` phase table, `configure` schema** (`reviewer_models` now read), README.
9. **Tests:** `test_assessing_risk_contract` (assessor path, Medium audit line), `test_specifying_work_items_response_contract`, `test_feature_skills_contract`, `test_defining_architecture_contract`, `test_skill_map` (agents read-only, models), `test_configure`.
10. **Version** 0.9.2 with `scripts/bump_version.py`.

## Eval gate

E5, E10, E13, R5, S1–S6 and A1–A3 on Sonnet; the `opus`-tagged ones among them on Opus. Compare with `docs/evidence/baselines.md`; record in it.

## Out of scope (tracked elsewhere)

- `check-approval` script (design §10): not in step 7's list.
- Epic "halt after each section" to High only: step 10 split of `specifying-epics` (#50).
- #10 Part A and Part B.
