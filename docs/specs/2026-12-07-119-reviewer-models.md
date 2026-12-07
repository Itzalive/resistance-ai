# Reviewer models: Opus for the Medium spec audit and plan review (#119)

Triage: Work item. Risk: High (`RISK.md`: `skills/triaging-work/**`). Lenses: test-integrity, ai-and-model.
Status: draft. Sections 1–5 approved by the owner one at a time, 2026-12-07; awaiting self-review, audit and
`[SPEC-APPROVED]`.

## 1. Main body

**What starts it.** A skill dispatches an independent reviewer for Medium work: the spec audit
(`specifying-work-items`, `references/audit.md`) or the plan review (`writing-plans` step 9: the `risk-assessor` and
the alignment `auditor`). The skill takes the model from `triaging-work`'s "Reviewer models" table.

**Rules.**

1. The Medium spec audit runs on `opus`, where it ran on `sonnet` (D1).
2. The Medium plan review, both the `risk-assessor` and the alignment `auditor`, runs on `opus`, where it ran on
   `sonnet` (D1).
3. Unchanged: Low and Medium epic, architecture, feature-map and feature audits stay on `sonnet` (A4); High stays on
   `opus` throughout; code review stays on `opus` for every class.
4. `reviewer_models.<class>` in `.claude/resistance-engine.json` still replaces the audit, risk-assessor and
   alignment model for its class (A5). The text describing the defaults (`configure`, its schema description, the
   README) is updated to match.
5. Every place that states the Medium model says the same thing (the list in A2), including design §1, §7, §10, §15
   and Q1. §7 keeps its rule that the review log measures findings by model and class, and records that the owner
   decided this before the measured trigger fired (A6).
6. When a Medium spec becomes High, the audit still runs again with `--risk-class high` (A7). The re-run exists for
   the High checks, not for a stronger model.

**What it owns.** Only which model is chosen. It doesn't change the auditor's prompt or what an audit checks, and it
doesn't touch #111's looser audit, which lands after this so that trial runs on one setup.

**Main risks.** Higher review cost on every Medium item (accepted under D1). A missed place would leave skills
disagreeing about the model, so a test checks that no skill file names `sonnet` for the Medium spec audit or plan
review.

## 2. Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | No script or hook enforces a model per class; the routing is text the skills follow, pinned by tests and evals | VERIFIED | Low | Grounding report, C1 | revert |
| A2 | The places that state the Medium spec-audit or plan-review model are: `triaging-work/SKILL.md` (gate table spec-review and plan-review rows; reviewer-models table spec-audit and plan rows), `design/SKILL.md:25`, `specifying-work-items/SKILL.md` ("its Sonnet audit") and `references/audit.md:7`, `writing-plans/SKILL.md:29`, `references/alignment.md:12`, `plan-document-reviewer-prompt.md:11,18`, `configure/SKILL.md:49`, `configure/schema.json` (`reviewer_models` descriptions), `README.md:13,154`, design §1, §7, §10, §15 (E5 row) and Q1 | VERIFIED | Low | Grounding report, C2 | revert |
| A3 | Tests and evals that pin Sonnet for the Medium spec audit: `tests/scripts/test_assessing_risk_contract.py:164`, `tests/test_review_contexts.py:73,83`, eval E5 (`prompt.md` description, `graders/fork-then-sonnet-audit.md`, `graders/log-records-model-and-class.md`), `evals/README.md:99`, `tests/test_eval_graders.py:429`. They change test-first to pin Opus for Medium | VERIFIED | Medium | Grounding report, C4 | revert |

**Applied unless you object** (approved by the owner with this section, 2026-12-07):

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A4 | Medium epic, architecture, feature-map and feature audits stay on `sonnet`. Design §7 groups them with the spec, but #119 and the comparison's evidence cover only the work-item spec and the plan | Medium | Grounding report, C3; #119 | flip that table row too |
| A5 | `reviewer_models.medium` keeps its meaning: one override for every Medium reviewer except code review; the text says which defaults it replaces | Medium | Grounding report, C5 | revert |
| A6 | Design §7 is amended, not replaced: "Why Sonnet is enough for Medium" becomes the reason the Medium epic and feature audits stay on Sonnet; the trigger line records the owner's decision ahead of the measured data, and the review log keeps measuring | Medium | design §7 | revert |
| A7 | E13 (Medium becoming High) still re-runs the audit on Opus with `--risk-class high`; its grader stands | Low | `evals/e13-medium-to-high/graders/audit-rerun-on-opus.md` | n/a |

## 3. Risk

**Class:** High, by the `RISK.md` floor (`skills/triaging-work/**`). **Lenses:** test-integrity, ai-and-model. No
lens finding is High, so there is no threat model: no model output reaches people or storage, no untrusted text
reaches a prompt, no new data goes to a provider, and no agent gains tools.

| id | Risk | Lens | Score | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A place in A2's list is missed, so skills disagree on the Medium model and the reviewers dispatched vary | correctness | 2×2 | Medium | A contract test fails if any skill file pairs Medium with `sonnet` for the spec audit or plan review |
| R2 | Changing the tests that pin "`sonnet` for Medium" reads as weakening a gate's test | test-integrity | 2×2 | Medium | Each changed assertion pins the new text (`opus` for Medium) and cites D1; none is removed without a replacement |
| R3 | E5's graders flip from Sonnet to Opus and its purpose (B23: no section stop on a Medium spec) is lost | test-integrity | 2×1 | Low | Only the two model checks change; E5 is re-run after the change |
| R4 | Review cost rises on every Medium item | ai-and-model | 2×3 | Medium | Accepted under D1; `--risk-class` in the review log measures it; `reviewer_models.medium: sonnet` turns it back for a repo |
| R5 | The second model's view a Sonnet auditor gave an Opus author (design §7) is lost | ai-and-model | 1×2 | Low | Accepted under D1; independence comes from the fresh context, which is unchanged |

## 4. Acceptance criteria

- **AC1.** **Given** a Medium work-item spec that has passed self-review, **when** `specifying-work-items` dispatches
  the independent audit, **then** the `auditor` is given `model: opus`, and the log entry records an Opus reviewer
  with `--risk-class medium`.
- **AC2.** **Given** a Medium plan, **when** `writing-plans` runs step 9 and the alignment check, **then** both the
  `risk-assessor` and the alignment `auditor` are given `model: opus`.
- **AC3.** **Given** Medium epic, architecture, feature-map or feature work, **when** its audit is dispatched,
  **then** the model is still `sonnet`.
- **AC4.** **Given** any class, **when** code review is dispatched, **then** the model is `opus`, as today.
- **AC5.** **Given** `.claude/resistance-engine.json` sets `reviewer_models.medium: sonnet`, **when** a Medium spec
  audit or plan review is dispatched, **then** Sonnet is used.
- **AC6.** **Given** the repository after the change, **when** the contract tests run, **then** a test fails if any
  skill file pairs Medium with `sonnet` for the spec audit or plan review; the changed assertions pin `opus` for
  Medium; and `uv run pytest -q` passes.
- **AC7.** **Given** design §1, §7, §10, §15 and Q1, `triaging-work`, `design`, `configure` (and its schema
  description) and the README, **when** they are read, **then** each states the same routing; §7 still says the
  review log measures by model and class, and records the owner's decision ahead of the measured trigger.
- **AC8.** **Given** eval E5 after the change, **when** it is run on Sonnet, **then** it passes with its graders
  checking for an Opus audit; its no-section-stop graders are unchanged.

## 5. Future work

| Item | Priority | Effort |
|---|---|---|
| After about 5 Medium items on Opus, compare the review log's design-defect findings per audit with the Sonnet-era Medium audits; keep or revert D1 | Medium | small (a retrospective query) |
| Decide whether Medium epic and feature audits follow (A4), on the same evidence | Low | small |
| Start #111's trial on this setup and note the switch date in its baseline | Medium | already planned |

## Evidence

The grounding report (repository-grounded verification, claims C1–C5) is appended below once it returns.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The Medium spec audit and Medium plan review move to Opus; code review stays on Opus | Code review to Sonnet: the field comparison's one branch where neither model found the remaining gap doesn't show Sonnet is enough, and an Opus reviewer's rating got a guard fixed in another run | Owner, 2026-12-07 (#119) | Design §7's measured trigger ("Medium moves to Opus") is taken ahead of the data; the review log keeps measuring | Design Q1 (2026-12-05), for the work-item spec audit and plan review only |
