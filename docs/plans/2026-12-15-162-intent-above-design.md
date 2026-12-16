# Intent Above Design (#162 v1) Design

> **For agentic workers:** load resistance-engine:executing-plans to carry out this design group by group.

**Goal:** The work-item spec holds only intent; its design content moves to the design document (#144's plan); the shard step always runs; the owner signs off intent and four kinds of design decision; one audit round.

**Spec:** issue #162, its body and comments (owner-agreed layers 2026-12-12, audit rule 2026-12-13) — decisions applied: v1 points 1–6 and the Audit rule

**Architecture:** no model

**Open decisions:** none (R1 and R2 decided by the owner, D16–D17) — assumptions: A1–A4

**Size:** 7 tasks in 4 groups, 0 entry paths (skill text and two check scripts)

**Trust boundary:** unchanged

**Risk:** Medium — lenses: test-integrity, external-contracts

**Confidence:** 80% — skill text can't be judged by the session that wrote it; unknowns: whether one audit round lets an intent gap through that a second round caught (the e05/e10 comparison samples it), and how downstream specs written to the old template fare under the new `check-spec.py` (A3).

**Alignment:** [APPROVED - READY FOR EXECUTION]

Triage: Work item. Risk: Medium. Lenses: test-integrity, external-contracts. Starts at: writing-plans (the issue is the approved spec, as #144's was). Tasks 1–6 change no `RISK.md` path. The plan's `risk-assessor` found two High risks (R1, R2): decisions here change how rules in High-path files apply. The owner decided both (D16, D17) and asked that the High-path edits they need be made last, in isolation, as a High change of their own (Task 7, group G4: `Triage: Small. Risk: High (RISK.md: assessing-risk, triaging-work). Lenses: test-integrity.`).

**Order note:** Task 1 and Task 2 were written before the plan's `risk-assessor` and self-review ran. They were re-checked against the register afterwards (R5's fixes are in Task 1).

## Approach

The spec stays a file and keeps its name, path and gates, and it shrinks to intent: what the change is for, its slices, its behaviour rules and acceptance criteria, what it must not change, what it relies on, its risks and its non-goals. Everything about *how* moves to the design document that `writing-plans` already writes. The owner signs the intent. A design decision reaches the owner only when it is one of four kinds, and only one of those kinds (a behaviour change) reopens the intent. That removes the loop #132, #142 and #93 show: planning or code learns something, the spec is wrong, and the spec goes back through review and sign-off.

Each decision, its reason and the alternative it rejected:

- **D1. Intent is its own file: the spec, at its usual path.** The design is the plan document. Rejected: an intent header inside the design document. The owner signs a High intent before any design exists; a design edit would then touch a signed file, and every reader of a spec path (`build`, `check-plan.py --spec`, the `risk-assessor`, code review's approval baseline, `assessing-risk/closed.md`) would change. "Merging" here means the design content leaves the spec, not that the two files become one: no content appears in both.
- **D2. Skill names stay** (`specifying-work-items`, `writing-plans`), so routing, the skill map and `triaging-work`'s gate table (High) are unchanged.
- **D3. The intent's sections:** header (triage line, status, `**Shards:**` result), `## Problem`, `## Slices` (ranked, each shippable and testable alone), `## Behaviour rules` (with the interface contract when it is the High shard), `## Capability grounding` (what users can do today, the existing controls the intent relies on, each confirmed), `## Assumptions surface`, `## Risk` (with the threat model when the lenses call for one), `## Acceptance criteria`, `## Must not change`, `## Non-goals`, `## Open questions` (while any is open), `## Known issues` (when the audit hands any down), `## Decision log`, and an evidence section when there is one. Removed from the spec: implementation-shaping mechanics, the places each trust rule applies (`writing-plans`' trust-boundary table already lists them), the runtime path and sync mechanics rules of "Writing the work item body", supporting sections other than the evidence, and `## Future work`, which `## Non-goals` replaces.
- **D4. `## Must not change` stays in the intent, as behaviour.** Its rows are "the behaviours the change sits beside" from point 1's capability grounding, in Given / When / Then with concrete values, which is intent, not implementation. A row names a file, test or line only when it records a risk closed by an existing control, which `assessing-risk/closed.md` (High) requires and which is a risk acceptance the owner should see. Rejected: moving all must-not-change rows to the design, which would hide behaviour the owner signs from the owner and break `writing-plans/references/testing.md` §4 and S8 for no gain.
- **D5. The threat model is sized to the attacker** (point 5) and stays in the intent, since `triaging-work`'s High spec row and the security lens (High paths) put it there. It names the attacker and the controls already in place (human review of the output included), then, for confidentiality, integrity and availability, the gap those controls leave. The mechanism for each gap is designed in the design document. Rejected: repository proof for every pillar's defence in the spec (cause 1).
- **D6. The shard step always runs**, at step 3 before the body, and the header records its result (`**Shards:** one document — <why>`, or the shard's place in its feature or split). `check-spec.py` fails a spec without it. New triggers: size (more than about eight decisions, or more than one design document expected) and mixed risk: when one part is High and the rest isn't, the High part is its own shard, goes first, and owns the interface contract the others respect. In `writing-plans`, a design that needs more than one document goes back to the shard step; this replaces "split them before writing tasks" for work with a spec. `check-plan.py` fails a design that says another document covers part of its spec (`**Covered elsewhere:**`), since that is a missed shard.
- **D7. The owner signs the intent once.** A High spec still stops after its first reply (the assumptions surface and blocking questions: fail-closed is unchanged); after the answers, the whole intent is written in one pass and approved with one `[SPEC-APPROVED]`. Section-by-section approval of the rest goes. Medium is unchanged: the owner reads the *applied unless you object* list and work doesn't wait.
- **D8. Design decisions of the four kinds go to the owner from `writing-plans`:** one that changes behaviour (it is intent: amend the spec, which reopens sign-off), can't be undone cheaply, accepts a risk, or is cross-cutting (it also becomes a `defining-architecture` decision record with `obligations`). The last three are recorded in the design with the owner's name and date and don't amend the spec. Every other design decision is made, recorded with its reason and checked by the plan's reviews, as now.
- **D9. The spec-time `risk-assessor` (#142) stays, on the intent, for High.** Its High risks reach the owner with the intent's sign-off, which is the one approval left. The plan's assessor already covers the design and the High shard's contract. Rejected: moving it to the design (its High risks would reach the owner after sign-off: the reopen loop again); running it only on the contract (it misses a single High work item with no shards).
- **D10. One audit round** (Audit rule 1–2). Blocking findings that touch intent (a slice, rule, criterion, must-not-change row, non-goal, risk or grounding claim) or the High shard's contract are fixed, and the same auditor confirms the fixes, once, without re-auditing the rest. Every other finding goes in the spec's `## Known issues` as `K<n>`; `writing-plans` carries each into the design, fixed or kept with its reason, and `check-plan.py --spec` fails a design that names none of them. The self-review is one forked pass, as #144 made it for plans. The circuit breakers go with the loops they broke.
- **D11. The work-item spec audit trials an Opus plus Sonnet pair; Opus stays the default.** First deferred, since `triaging-work`'s Reviewer models table (a High path) names the spec audit's model; the owner then approved the trial (2026-12-15) and asked that it be measurable and stated as a trial, not a default. Task 8 adds it, alone, at High. A `sonnet` auditor runs beside the `opus` one, in parallel, on the same inputs, in the one round; a blocking finding from either goes back, and each confirms the fixes to its own. The pair logs one entry, `--reviewer-model opus+sonnet`, and each finding names the models that raised it (`raised_by`, validated by `review-log.py`); `gather.py` counts the pair's audits and the blocking findings each model alone raised, and those both raised. After ten paired audits the owner reviews each blocking finding only `sonnet` raised; the pair stays if at least two were real gaps, not judgement calls, that would otherwise have surfaced only later (an amendment, a checkpoint or code review finding), and each verdict is recorded with the decision. Otherwise the spec audit goes back to `opus` alone, and e10's `sonnet-auditor-in-pair` grader goes with it. **Reversed (owner, 2026-12-16):** the first rule kept the pair on one blocking finding Opus missed, which any second auditor passes (the audit-noise runs), Opus included.
- **D12. Deterministic gate items move into `check-spec.py`** (Audit rule 3): a `**Status:**` line; an approved status with an open question still open; the shard result; the intent's sections; decision ids that resolve (as now); and every repository path cited in `## Capability grounding` existing. The auditor no longer raises what the script checks.
- **D13. `references/grounding.md` becomes capability grounding.** The Explore subagent confirms today's behaviour (the must-not-change rows) and the existing controls the intent relies on. Its code checks (signatures, schema, configuration, supply chain and the checklist with its `config.py` and Bedrock/MCP lines) go: `writing-plans` step 2 already grounds the design in code.
- **D14. `SPEC_RUBRIC.md` holds the intent checks once; `SPEC_REVIEW_MANIFEST.md` holds the procedure.** Both names stay, since README names them as repo-root overlays. Today they repeat each other.
- **D16. Owner, 2026-12-15 (R1): the intent and the design together meet the security lens.** The intent's threat model names the attacker, the controls in place (file and symbol, confirmed) and the gap per pillar; the design gives each gap's control and test. `assessing-risk/lenses/security.md`'s "in the spec or PR" stays true; its wording gets a small clarification as part of Task 7. The template, rubric and `standards.md` follow this shape.
- **D17. Owner, 2026-12-15 (R2): the owner's sign-off recorded in the design is the High gate for a plan-time decision of the four kinds.** A decision found while planning that can't be undone cheaply, accepts a risk or is cross-cutting raises the work's class when it is High (the plan's **Risk** line records it, and the higher class's later gates apply: survivability's full lanes, `security-review`). The owner decides it in the design, and the spec is not re-approved. Only a decision that changes behaviour amends the spec. This changes `triaging-work`'s Re-triage and the specifying row of `assessing-risk`'s table, which Task 7 does.
- **D18. Owner, 2026-12-15: minor version bump,** with an "Upgrading past #162" README note: the intent's new sections, the `Shards:` and `Status:` lines, and `**Covered elsewhere:**` now failing `check-plan.py`. An old spec meets the new check only when amended (A3).
- **D19. Step numbers 1–11 stay** (R3): steps 8 and 9 are rewritten in place, so "`specifying-work-items` step 11" in `assessing-risk`, `agents/risk-assessor.md`, the design record and the pins stays right.
- **D20. One audit round, its edges** (R4): a rise in class still re-runs the audit at the new class's model (`triaging-work`); a failed confirmation of intent fixes goes to the owner with the findings, with no further rounds; the round is logged `APPROVED` when every blocking finding left is a known issue (`K<n>`).
- **D21. A reshard of an approved spec** (R9) splits its slices into new specs, each signed off once; it is not an amendment of the original's rules. A design written before the upgrade with `**Covered elsewhere:**` gets the README note.
- **D15. Point 6 goes in `writing-skills`:** a change that adds a rule to a skill, template or rubric names what it removes, or why nothing could go, in its PR, and the rule needs a failure seen in a run. This PR does so for itself (the PR body's table).
- **D22. Owner, 2026-12-16: the template is sorted section by section** (the first e05/e10 runs made specs 12–17% longer than main's). Intent the owner signs keeps its section: Problem, Slices, Behaviour rules, Capability grounding, Acceptance criteria, Non-goals, Open questions, the decision log. Split by framing: **Risk** keeps the class and lenses, who could be harmed and how, what must never happen, and the risks the owner accepts; a risk that changes the intent becomes a rule, non-goal or criterion; the scored register, the controls in place, the gaps and each gap's control move to the design. **Must not change** keeps the user-visible behaviour; the tests that pin it and their files move to the design. **Assumptions surface** keeps assumptions about behaviour and users; assumptions about code move to the design's `## Assumptions`. Gate material that stays, because it exists before any design: the header lines, `## Known issues` (the audit's hand-off) and `## Closed risks` (only for a risk closed by a control already in the code, which sets the class at spec time; it replaces `## Evidence` and the spec's register for that case). Deleted: `## Evidence` (the grounding report goes to the auditor, and `writing-plans` step 2 grounds the design again against the code) and the template's restated guidance.
- **D23. The spec-time `risk-assessor` (#142) stays, aimed at the intent:** it reports, for each risk, the rule, non-goal, criterion or accepted risk that answers it, or that it is the design's. Its register isn't kept in the spec; a design-level risk becomes a known issue `K<n>`, and the plan's assessor scores every risk again, carrying only `## Closed risks`. `writing-plans`' `spec-register.md` shrinks to that.
- **D24. The High-path edits D22 needs go alone, at High (Task 10):** `assessing-risk/closed.md` records a spec-time closure in `## Closed risks`, and the security lens moves the controls in place and the gaps from the spec to the design, leaving the attacker and what must never happen in the spec. `triaging-work` is untouched.

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | Intent is the spec file, not a header in the design (D1) | Medium | `check-plan.py --spec`, `assessing-risk/closed.md`, `build` all take a spec path | Task 3 and 4's text moves into the design template; every spec-path reader changes, including High paths |
| A2 | Must-not-change rows stay in the intent as behaviour (D4) | Medium | `writing-plans/references/testing.md` §4 reads them from the spec; S8 | Rows move to the design's `## Must not change`; testing §4 and S8 change |
| A3 | A spec written to the old template meets the new `check-spec.py` only when amended, and the amendment rule already says to fix errors in the touched sections and list the rest for the owner | Medium | `references/self-review.md` "For an amendment"; S7's fixture is an old-template spec | An old spec reports missing intent sections on amendment; the owner sees them as a list, not a blocker |
| A4 | The feature layer needs no new check script: a feature design's shard map is already required at step 4 and audited | Low | `specifying-features` step 4, `FEATURE_RUBRIC.md` | A feature check script is added later |

## Must not change

| Id | Given / When / Then |
|---|---|
| MNC1 | Given a High work item, when `specifying-work-items` starts, then its first reply is only `## Assumptions surface` plus blockers or blocking questions, and no spec body is drafted while a High ambiguity is open (S1, S2). |
| MNC2 | Given a Medium spec, when it is written, then it is written in one pass with no section stop, gets a forked self-review then an Opus `auditor`, and the owner's list doesn't hold the work (E5). |
| MNC3 | Given a High spec, when it is written, then the `risk-assessor` on Opus runs before the self-review fork, and the audit on Opus after it (E10, `test_spec_time_risk_contract.py`). |
| MNC4 | Given an approved spec whose behaviour changes, when it is amended, then the change is a new decision-log row superseding the old, the amendment's review is logged with `--reason "amendment D<n>"`, and the owner signs it off (S7). |
| MNC5 | Given a risk closed by a control already in the code, when the spec records it, then it has a must-not-change row with the test file, entry point and the control's file and lines (`assessing-risk/closed.md`). |
| MNC6 | Given any of `hooks/**`, `RISK.md`, `skills/assessing-risk/**`, `skills/triaging-work/**`, `skills/configure/**`, when this work is done, then none has changed (`git diff main -- <paths>` is empty). |

## Risk register

Written in this session; the plan-stage `risk-assessor` runs on this document before execution (step 9), and its rows are added below.

| Id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | One audit round lets a real intent gap through that a second round would have caught | test-integrity | 2 × 2 = 4 | Medium | Intent-touching blocking findings still go back and are confirmed; the rest are carried to the design (`K<n>`, checked by script); code review and checkpoints still run; e05/e10 comparison |
| R2 | A spec written to the old template fails the new `check-spec.py` | external-contracts | 2 × 3 = 6 → 4 (impact 2 caps at Medium) | Medium | A3: on amendment, errors outside the touched sections go to the owner as a list; README upgrade note |
| R3 | An edit drops a pinned rule that #162 doesn't reverse | test-integrity | 2 × 2 = 4 | Medium | Contract tests change only where a pin's rule is reversed; each changed pin is named in the PR with the point that reverses it |
| R4 | A design decision of the four kinds is made without the owner because the planner misclassifies it | correctness | 2 × 2 = 4 | Medium | `writing-plans`' self-review item 1 already looks for these; code review reclassifies from the diff |
| R5 | A High path's text goes stale against the new skills (for example `triaging-work` naming a spec gate that no longer exists) | test-integrity | 2 × 2 = 4 | Medium | D2, D9, D11, D19 keep the High paths' statements true; the two that can't stay true went to the owner (D16, D17) and change in Task 7 only |

From the plan's `risk-assessor` (Opus, fresh context), scored by it; the ids above are this document's, these are its own, prefixed `RA`:

| Id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| RA1 | The intent's threat model contradicts `security.md:25` (High path) | overlay match | 3 × 2 = 6 | High | Owner decided: D16; Task 7 clarifies the lens |
| RA2 | A plan-time High decision skips the High spec gates `triaging-work`'s Re-triage requires | overlay match | 3 × 2 = 6 | High | Owner decided: D17; Task 7 changes Re-triage |
| RA3 | Renumbered steps break "step 11" citations on High paths and pins | test-integrity | 2 × 2 = 4 | Medium | D19 |
| RA4 | One audit round leaves re-triage, failed confirmation and the logged verdict undefined | correctness | 2 × 2 = 4 | Medium | D20, each pinned |
| RA5 | Old specs fail `check-spec.py`; false positives on glob tokens and on "awaiting [SPEC-APPROVED]"; `## Open questions` not in D3 | external-contracts | 2 × 3 = 6, capped | Medium | Task 1 skips glob tokens, matches approval only as the status value, D3 lists `## Open questions`; D18's note; A3 |
| RA6 | Pins removed where #162 doesn't plainly reverse them (trust-rule places, Covered elsewhere, Future work, CIA message) | test-integrity | 2 × 2 = 4 | Medium | The PR maps each changed pin to its point; the trust-rule places pin moves to `writing-plans`' trust-boundary reference before the template's goes |
| RA7 | The callers table missed several readers | correctness | 2 × 3 = 6, capped | Medium | Rows added below |
| RA8 | Task 1 ran before the plan's reviews | agent actions | 1 × 3 = 3 | Medium | Order note above; Task 1 re-checked against RA5 |
| RA9 | A reshard reads as an amendment and brings the loop back; old multi-plan designs fail | correctness | 2 × 2 = 4 | Medium | D21 |
| RA12 | `assessing-risk/SKILL.md`'s specifying row says "the design" | overlay match | 1 × 2 = 2 | Low | Task 7 |

## Callers and blast radius

Searched `skills/`, `agents/`, `tests/`, `evals/`, `docs/design/`, `README.md` for the spec's sections and rules (`Must not change`, `Future work`, `Threat Model (CIA)`, section-by-section, "Amending an approved spec", circuit breaker, grounding report, `SPEC_RUBRIC`).

| Changed | Caller, test or assert | Kind | Task | What changes |
|---|---|---|---|---|
| spec sections | `skills/specifying-work-items/scripts/check-spec.py`, `tests/scripts/test_check_spec.py` | reader, asserts | 1 | new required sections, shard line, status checks |
| `**Covered elsewhere:**`, `## Known issues` | `skills/writing-plans/scripts/check-plan.py`, `tests/scripts/test_check_plan.py` | reader, asserts | 2 | missed-shard error; known-issue coverage |
| template, rubric, manifest, audit, self-review | `tests/scripts/test_specifying_work_items_response_contract.py`, `tests/test_review_contexts.py` | asserts | 3 | pins move only where a point reverses them |
| threat model, risk-assessor | `tests/scripts/test_spec_time_risk_contract.py` | asserts | 3 | unchanged except the template's register sentence where D3 rewords it |
| "Amending an approved spec" | `skills/writing-plans/SKILL.md`, `skills/executing-plans/SKILL.md` (PLAN_HOLE) | readers | 4 | only a behaviour change amends the spec |
| shard triggers | `skills/specifying-features/SKILL.md`, `references/FEATURE_RUBRIC.md`, `tests/scripts/test_feature_skills_contract.py` | readers | 4 | mixed-risk and size triggers |
| design phase table | `skills/design/SKILL.md` | reader | 4 | High row: one approval of the intent |
| split into several plans | `skills/writing-plans/SKILL.md` "Scope: one plan or several", "Sizing by rule" | reader | 4 | with a spec, a split goes back to the shard step (D6) |
| spec description | `README.md` "Authoring defaults" and the spec description | doc | 5 | empirical code verification moves to `writing-plans` |
| new-rule rule | `skills/writing-skills/SKILL.md`, `tests/scripts/test_writing_skills_contract.py` | reader | 4 | D15 |
| High spec holes amend the spec | `skills/writing-plans/references/testing.md` §4, `references/trust-boundary.md`, `skills/executing-plans/references/subagents.md`, their pins | readers | 4 | only a behaviour change amends; the other three kinds go to the owner in the design (D8, D17) |
| what a spec holds | `agents/risk-assessor.md` ("rules, decisions, mechanics"), `agents/auditor.md` ("grounding report") | readers | 4 | intent wording |
| old-template fixtures | `evals/fixtures/notes-variants/s7/`, `p6/`, `specs/` (S3, S7, P6) | fixtures | 5 | left in the old template on purpose: they are approved specs written before the upgrade (A3) |
| Re-triage, security lens, specifying row | `skills/triaging-work/SKILL.md`, `skills/assessing-risk/lenses/security.md`, `skills/assessing-risk/SKILL.md` | High paths | 7 | D16, D17 only |
| graders | `evals/s2-*`, `evals/s7-*`, `evals/s9-*`, `evals/e05-*`, `evals/e10-*` | graders | 5 | changed only where a point reverses what they check |
| design record | `docs/design/skill-architecture.md` §1, §9, §10 | doc | 5 | reversed decisions recorded |

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–2 | the two check scripts and their tests | no |
| G2 | 3–4 | the intent skill and the design skill that takes its content | yes |
| G3 | 5–6 | evals, the design record, measurement | yes |
| G4 | 7 | the High-path edits the owner approved (D16, D17), alone, at High | yes |
| G5 | 8 | the audit pair (D11), alone, at High | yes |
| G6 | 9 | the template sorted into intent and design (D22, D23) | yes |
| G7 | 10 | the High-path edits D22 needs (D24), alone, at High | yes |
| G8 | 11 | `triaging-work` and `configure` in line with D22 and the trial; the tighter keep rule, alone, at High | yes |

### Task 1: `check-spec.py` checks the intent and the gate items a script can decide

**Covers:** MNC6; D3, D6, D12
**Files:** `skills/specifying-work-items/scripts/check-spec.py`, `tests/scripts/test_check_spec.py`
**Decisions:** D3, D6, D12, A3
**Tests:** a spec missing each new section fails on that one alone (slices, capability grounding, non-goals); a spec with no `**Shards:**` line fails, and one with it passes; a spec with no `**Status:**` line fails; an approved status with an open question fails, and the same spec with the question answered passes; a missing path cited in capability grounding fails and an existing one passes; future work and must-not-change are no longer required by the script for Low (must-not-change stays required for Medium and High). Existing passing fixtures gain the new sections; no existing negative test is weakened.

### Task 2: `check-plan.py` sends a missed shard back and carries known issues

**Covers:** D6, D10
**Files:** `skills/writing-plans/scripts/check-plan.py`, `tests/scripts/test_check_plan.py`
**Tests:** a design with a `**Covered elsewhere:**` line fails with "go back to the shard step"; with `--spec`, a spec's `K1` that the design never names fails, and naming it passes; a spec with no known issues adds no error.

### Task 3: `specifying-work-items` holds intent

**Covers:** MNC1–MNC5; points 1–5, Audit rule
**Files:** `skills/specifying-work-items/**`, `tests/scripts/test_specifying_work_items_response_contract.py`, `tests/scripts/test_spec_time_risk_contract.py`, `tests/test_review_contexts.py`
**Decisions:** D1–D7, D9–D14, D16, D19, D20
**Tests:** pins for the new rules first (the shard step is unconditional; one audit round; only intent findings go back; known issues are handed down; threat model names the attacker and existing controls first; grounding is capability-level and its leftover lines are gone; section approval after the assumptions surface is gone); pins for MNC1–MNC5 stay as they are; steps 1–11 keep their numbers (the step-11 pins and `CONDITIONAL_REFERENCES` keys unchanged), and the one changed key is `shards.md`'s condition, now unconditional at step 3 (point 3); pins for D20's three edges (a rise in class re-runs the audit, a failed confirmation goes to the owner, `APPROVED` is logged when only `K<n>` remain); a pin for D16's threat model (the attacker, the controls in place with file and symbol, the gap per pillar, each gap's control and test in the design). Word count of the skill falls.

### Task 4: the design document takes the design, and the owner sees only the four kinds

**Covers:** points 2, 3, 4, 6
**Files:** `skills/writing-plans/SKILL.md`, `skills/executing-plans/SKILL.md`, `skills/specifying-features/SKILL.md`, `skills/specifying-features/references/FEATURE_RUBRIC.md`, `skills/design/SKILL.md`, `skills/writing-skills/SKILL.md`, their contract tests
**Decisions:** D6, D8, D15, D17, D21
**Tests:** pins: a design needing more than one document goes back to the shard step; the four kinds and which one amends the spec; known issues carried; the High part is its own shard first and owns the contract; a new rule names what it removes; a can't-undo, risk-accepting or cross-cutting decision is decided by the owner in the design, raises the plan's **Risk** line when High, and doesn't amend the spec (D17); a reshard of an approved spec makes new specs, each signed off once, not an amendment (D21).
**After:** Task 3

### Task 5: evals and the design record

**Covers:** the issue's evidence items
**Files:** `evals/**` graders named above where reversed, `docs/design/skill-architecture.md`, `README.md`
**Tests:** `tests/test_evals_layout.py`, `tests/test_eval_graders.py`; the design record names each reversed decision.

### Task 6: measurement

**Covers:** the hand-off's measurement
**Files:** `docs/evidence/specifying-work-items/2026-12-15-162-intent-comparison.md`
**Tests:** none: it records e10 and e05 on main and on this branch (intent and design words, sign-off requests, audit rounds, review tokens to approval), or what blocked the runs.

### Task 7: the High-path edits the owner approved, in isolation

**Covers:** D16, D17, RA12
**Files:** `skills/assessing-risk/lenses/security.md`, `skills/triaging-work/SKILL.md`, `skills/assessing-risk/SKILL.md`, their contract tests
**Decisions:** D16, D17
**Tests:** pins: the security lens names the intent for the attacker, controls and gaps and the design for each gap's control and test; Re-triage says a plan-time High decision is the owner's sign-off in the design, and that only a behaviour change amends the spec; the specifying row says intent. Its own code review at High and survivability with both lanes in full, scoped to this task's commits.
**After:** Task 6

### Task 8: the Opus plus Sonnet spec audit pair (D11), a measured trial, in isolation

**Covers:** D11, the issue's Audit rule item 1
**Files:** `skills/triaging-work/SKILL.md`, `skills/specifying-work-items/references/audit.md`, `skills/specifying-work-items/SKILL.md`, `skills/recording-runs/scripts/review-log.py` and `SKILL.md`, `skills/running-retrospectives/scripts/gather.py` and `SKILL.md`, `evals/e05-medium-spec/graders/fork-then-opus-audit.md`, `evals/e10-high-spec/graders/sonnet-auditor-in-pair.md`, `README.md`, `docs/design/skill-architecture.md`, their tests
**Decisions:** D11
**Tests:** pins: `opus` stays the spec audit's model in the table and the dispatch sentence; `audit.md`'s trial block adds a second auditor with the same inputs, keeps one round, has each auditor confirm its own findings, logs one pair entry with each finding's models, and says what decides whether the pair stays; `triaging-work` calls the pair a trial, not a default; #119's no-Sonnet pins hold outside the trial block. `review-log.py` refuses a pair entry whose findings don't name models from the pair, and a pair outside `INDEPENDENT_AUDIT`; a single-auditor entry is unchanged. `gather.py` counts first-round pair audits and the blocking findings by `opus` alone, `sonnet` alone and both. Its own checkpoint review (G5), code review at High and survivability with both lanes in full, scoped to this task's commits.
**After:** Task 7

### Task 9: the template holds only intent (D22, D23)

**Covers:** the owner's 2026-12-16 review, item 1
**Files:** `skills/specifying-work-items/references/{spec-template,standards,SPEC_RUBRIC,spec-risk,grounding,self-review,audit}.md`, `scripts/check-spec.py`; `skills/writing-plans/SKILL.md`, `references/spec-register.md`; `skills/design/SKILL.md`; `agents/risk-assessor.md`; their tests; the evidence document
**Decisions:** D22, D23
**Tests:** pins: the template lists exactly the intent sections and the three gated ones; `## Risk` holds who is harmed, what must never happen and accepted risks, and names the design for the register and controls; `## Must not change` names the design for the tests; the assumptions surface names the design for code assumptions; no `## Evidence`, `## Threat model` or register in the template; the risk-assessor's spec return names the intent change for each risk. `check-spec.py`: a High security, privacy or AI spec must name who could be harmed in `## Risk`; a `## Threat model` or `## Evidence` section, or a register table in `## Risk`, is reported as design material (advice). The template's words go down from main's 960. Then e05 and e10 again, spec words reported against main.
**After:** Task 8

### Task 10: the High-path edits D22 needs (D24), in isolation

**Covers:** D24
**Files:** `skills/assessing-risk/closed.md`, `skills/assessing-risk/SKILL.md`, `skills/assessing-risk/lenses/security.md`, `skills/reviewing-code/SKILL.md`, their contract tests
**Decisions:** D24
**Tests:** pins: a spec-time closure is recorded in the spec's `## Closed risks`; the lens puts the attacker and what must never happen in the spec, and the controls in place, the gaps and each gap's control and test in the design (with no design, the plan; with no plan, the PR). Its own checkpoint (G7), code review at High and survivability with both lanes in full.
**After:** Task 9

### Task 11: `triaging-work` and `configure` in line with D22 and the audit trial, in isolation

**Covers:** D11, D22 (owner, 2026-12-16: approves both High-path edits)
**Files:** `skills/triaging-work/SKILL.md`, `skills/configure/SKILL.md`, `skills/configure/schema.json`, `skills/specifying-work-items/references/audit.md`, their contract tests
**Decisions:** D11 (keep rule reversed), D22
**Tests:** pins: the High spec gate and the Spec row say who could be harmed and how and what must never happen, with the controls in the design, and every other "threat model" sentence in `triaging-work` is a known design-side one; the Spec audit row and `configure` name the trial with no key for it; the keep rule is the owner's review of Sonnet's unique blocking findings, two real gaps keeping the pair. Its own checkpoint (G8), code review at High and survivability with both lanes in full.
**After:** Task 10
