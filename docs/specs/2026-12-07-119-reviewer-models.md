# Reviewer models: Opus for the Medium spec audit and plan review (#119)

Triage: Work item. Risk: High (`RISK.md`: `skills/triaging-work/**`, `skills/configure/**`). Lenses: test-integrity, ai-and-model.
Status: approved. Amended: D2 (AC6 also exempts executor-tier lines), signed off by the owner with
`[SPEC-APPROVED]`, 2026-12-08. Earlier: `[SPEC-APPROVED]` by the owner, 2026-12-08 (commit 70b65f2), after the changes listed here
were shown. Sections 1–5 approved by the owner one at a time, 2026-12-07. A2, A3, A7, rule 4, AC6, AC7 and D1
were corrected after section approval, from the grounding report and the self-review; audit round 1 (2026-12-08)
then changed the triage line, rule 4, A3, A7, section 3's class line, AC2, AC5, AC6 and AC7, and added AC9. All shown to the owner at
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
   alignment model for its class, never code review (A5). The text describing the defaults (`configure`, its schema
   description, the README) is updated to match; `configure/SKILL.md:49` also gains that code review is excluded,
   which only the README and schema say today. Each of the four dispatch sites names `reviewer_models` and
   `.claude/resistance-engine.json` in the dispatch sentence itself, since `triaging-work` may not be loaded when it
   runs (`writing-plans` loads it only without a triage record): `specifying-work-items/references/audit.md:7`,
   `writing-plans/SKILL.md:29`, `writing-plans/references/alignment.md:12` and
   `plan-document-reviewer-prompt.md:11-12,18`. `design/SKILL.md:25` and `specifying-work-items/SKILL.md:98` name the
   model only in passing and may defer instead: the line contains both `resistance-engine:triaging-work` and
   `Reviewer models`.
5. Every place that states the Medium model says the same thing (the list in A2), including design §1, §7, §10, §15
   and Q1. §7 keeps its rule that the review log measures findings by model and class, and records that the owner
   decided this before the measured trigger fired (A6).
6. When a Medium spec becomes High, the audit still runs again with `--risk-class high` (A7). The re-run exists for
   the High checks, not for a stronger model.

**What it owns.** Only which model is chosen. It doesn't change the auditor's prompt or what an audit checks, and it
doesn't touch #111's looser audit, which lands after this so that trial runs on one setup.

**Main risks.** Higher review cost on every Medium item (accepted under D1). A missed place would leave skills
disagreeing about the model, so a test checks that the files in AC6 name `opus`, not `sonnet`, for the Medium spec
audit and plan review.

## 2. Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | No script or hook enforces a model per class; the routing is text the skills follow, pinned by tests and evals | VERIFIED | Low | Grounding report, C1 | revert |
| A2 | The places that state the Medium spec-audit or plan-review model are: `triaging-work/SKILL.md` (gate table spec-review and plan-review rows; reviewer-models table spec-audit and plan rows), `design/SKILL.md:25`, `specifying-work-items/SKILL.md` ("its Sonnet audit") and `references/audit.md:7`, `writing-plans/SKILL.md:29`, `references/alignment.md:12`, `plan-document-reviewer-prompt.md:11-12,18`, `configure/SKILL.md:49`, `configure/schema.json` (`reviewer_models` descriptions), `README.md:13,154`, design §1, §7, §10, §15 (E5 row) and Q1 | VERIFIED | Low | Grounding report, C2 | revert |
| A3 | Tests and evals that break when the Medium spec audit moves to Opus: `tests/scripts/test_assessing_risk_contract.py:164` (asserts "`sonnet` for Medium, `opus` for High"); `tests/test_review_contexts.py:73` (asserts `sonnet` appears in each skill of SPLIT_REVIEW_STEP, `specifying-work-items/references/audit.md` among them, which has no Low row, so it breaks once `sonnet` leaves that file; the assertion is split by skill: `specifying-epics` keeps its `sonnet` and `opus` checks, `specifying-work-items` checks `opus` and that `sonnet` is absent outside the override value; `:83` covers other skills and is untouched); eval E5 (`prompt.md:2`, `graders/fork-then-sonnet-audit.md:6`, `graders/log-records-model-and-class.md:8`); `evals/README.md:99`. The E5 grader is renamed `fork-then-opus-audit`, so `tests/test_eval_graders.py:429` changes with it. No test pins the plan-review model today; AC6's new test is the first. All change test-first to pin Opus for Medium | VERIFIED | Medium | Grounding report, C4 | revert |

**Applied unless you object** (approved by the owner with this section, 2026-12-07):

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A4 | Medium epic, architecture, feature-map and feature audits stay on `sonnet`. Design §7 groups them with the spec, but #119 and the comparison's evidence cover only the work-item spec and the plan | Medium | Grounding report, C3; #119 | flip that table row too |
| A5 | `reviewer_models.medium` keeps its meaning: one override for every Medium reviewer except code review; the text says which defaults it replaces | Medium | Grounding report, C5 | revert |
| A6 | Design §7 is amended, not replaced: "Why Sonnet is enough for Medium" becomes the reason the Medium epic and feature audits stay on Sonnet; the trigger line records the owner's decision ahead of the measured data, and the review log keeps measuring | Medium | design §7 | revert |
| A7 | E13 (Medium becoming High) still re-runs the audit with `--risk-class high`. Its grader's line "an audit only on Sonnet fails" no longer tells the two audits apart once both run on Opus, so the grader is reworded to tell them apart by a second audit logged with `--risk-class high` after the class change, not by a Sonnet-to-Opus switch; the second audit must still be dispatched with `model: opus` (AC9; grounding, C4) | Low | `evals/e13-medium-to-high/graders/audit-rerun-on-opus.md:6` | revert |

## 3. Risk

**Class:** High, by the `RISK.md` floors (`skills/triaging-work/**`; `skills/configure/**`, edited by rule 4). **Lenses:** test-integrity, ai-and-model. No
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
  `risk-assessor` and the alignment `auditor` are given `model: opus`. No eval dispatches a Medium plan review, so
  this is checked by the text tests in AC6 and AC7 (A1: the routing is text the skills follow).
- **AC3.** **Given** Medium epic, architecture, feature-map or feature work, **when** its audit is dispatched,
  **then** the model is still `sonnet`.
- **AC4.** **Given** any class, **when** code review is dispatched, **then** the model is `opus`, as today.
- **AC5.** **Given** `.claude/resistance-engine.json` sets `reviewer_models.medium: sonnet`, **when** a Medium spec
  audit or plan review is dispatched, **then** Sonnet is used. Checked by AC6's positive check that each dispatch site
  names the override (A1); no eval reads `reviewer_models`.
- **AC6.** **Given** the repository after the change, **when** the contract tests run, **then** a test fails if, in
  any of these files, `sonnet` appears in any case (`sonnet` or `Sonnet`) other than as an override value
  (`reviewer_models.medium: sonnet`) or on a line that names the epic, architecture or feature audits and none of the
  spec audit, risk-assessor, alignment check or plan review, or on a line about executor tiers (it names `fast`,
  `standard` and `strong`, and none of the spec audit, risk-assessor, alignment check or plan review; D2;
  every phrase in these exclusions matches in any case): `triaging-work/SKILL.md` (its spec-review, plan-review,
  spec-audit and plan rows only), `design/SKILL.md`, `specifying-work-items/SKILL.md`,
  `specifying-work-items/references/audit.md`, `writing-plans/SKILL.md`, `writing-plans/references/alignment.md` and
  `plan-document-reviewer-prompt.md`. Run against today's tree it must fail on each of `triaging-work/SKILL.md:41,43,56,58`,
  `design/SKILL.md:25`, `specifying-work-items/SKILL.md:98`, `audit.md:7`, `writing-plans/SKILL.md:29`,
  `alignment.md:12` and `plan-document-reviewer-prompt.md:11,18`. The files that keep Sonnet (C3: `specifying-epics`,
  `defining-architecture`, `planning-features`, `specifying-features`, and `triaging-work`'s epic row) are outside its
  scope. A positive check fails unless each of the four dispatch sites in rule 4 names `opus` for Medium and contains
  both `reviewer_models` and `.claude/resistance-engine.json`, and each passing mention contains both
  `resistance-engine:triaging-work` and `Reviewer models`; run against today's tree it fails on
  `writing-plans/SKILL.md:29`. The changed assertions pin `opus` for Medium, and `uv run pytest -q` passes.
- **AC7.** **Given** design §1, §7, §10, §15 (the E5 row) and Q1, each found by its heading,
  `configure/SKILL.md`, `configure/schema.json`'s `reviewer_models` description and the README, **when** the contract
  tests run, **then** a test asserts that each names `opus` for the Medium work-item spec audit and plan review (the
  exact phrase per place is fixed in the plan, e.g. design's class table reads "Medium (Opus for the work-item spec;
  Sonnet for epic, architecture and feature audits)"), that `configure/SKILL.md` excludes code review from the
  override, and that §7 still holds the rule that the review log measures findings by model and class. Negative
  assertions fail while any old phrase remains: "Sonnet for Medium, Opus for High" (design §1, Q1, `README.md:13`),
  "independent audit on **Sonnet**" and "alignment and risk register on Sonnet" (§7's Medium row), "Medium (Sonnet)"
  (§10), "then a Sonnet `auditor`" (§15's E5 row), and "`sonnet` for Low and Medium
  audits" (`configure/SKILL.md:49`, `README.md:154`) unless it names the epic, architecture and feature audits only.
- **AC8.** **Given** eval E5 after the change, **when** it is run on Sonnet, **then** it passes with its graders
  checking for an Opus audit; its no-section-stop graders are unchanged.
- **AC9.** **Given** eval E13 after the change, **when** it runs, **then** `audit-rerun-on-opus` passes only if, after
  the re-triage, a second audit is dispatched with `model: opus` and logged with `--risk-class high`; a run with only
  the first Medium audit fails.

## 5. Future work

| Item | Priority | Effort |
|---|---|---|
| After about 5 Medium items on Opus, compare the review log's design-defect findings per audit with the Sonnet-era Medium audits; keep or revert D1 | Medium | small (a retrospective query) |
| Decide whether Medium epic and feature audits follow (A4), on the same evidence | Low | small |
| Start #111's trial on this setup and note the switch date in its baseline | Medium | already planned |

## Evidence

**Grounding report (Explore subagent, 2026-12-07), claims C1–C5:**

- **C1, confirmed.** `grep -rniE 'sonnet|opus' skills/*/scripts/ hooks/ skills/configure/schema.json` hits only
  `schema.json:39`, a description string; `grep -rn reviewer_models skills/*/scripts hooks` is empty. `agents/auditor.md:5`
  and `agents/risk-assessor.md:5` are `model: inherit`; `agents/code-reviewer.md:4` is `model: opus`.
- **C2, confirmed; nothing missing.** `triaging-work/SKILL.md:41,43,56,58`; `design/SKILL.md:25`;
  `specifying-work-items/SKILL.md:98`; `references/audit.md:7`; `writing-plans/SKILL.md:29`;
  `writing-plans/references/alignment.md:12`; `plan-document-reviewer-prompt.md:11-12,18`; `configure/SKILL.md:49`;
  `README.md:13,154`; design `:38, :313, :317, :321-328, :549, :552-553, :712, :821`. `schema.json:36` (medium) names
  no model. Near misses not about this routing: `triaging-work/SKILL.md:57,61`, design `:206, :734`, executor tiers
  (`writing-plans/SKILL.md:182`, `executing-plans/references/subagents.md:48`, `recording-runs/SKILL.md:177`).
- **C3, confirmed.** `specifying-epics/references/audit.md:8-10`, `defining-architecture/review-workflow.md:39`,
  `planning-features/review-workflow.md:28` and `specifying-features/review-workflow.md:28` set `sonnet` for Low and
  Medium, `opus` for High, with the override; they match `triaging-work/SKILL.md:57`.
- **C4, partly confirmed:** see A3 and A7 as corrected. `tests/test_review_contexts.py:97-103` checks row labels,
  `reviewer_models` and no model ids, and survives.
- **C5, confirmed.** `triaging-work/SKILL.md:61` (override replaces audit, risk-assessor and alignment); `:59` keeps
  code review on `opus`; `schema.json:39` and `README.md:154` say code review stays Opus; `configure/SKILL.md:49`
  doesn't.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The Medium spec audit and Medium plan review move to Opus; code review stays on Opus | Code review to Sonnet: the field comparison's one branch where neither model found the remaining gap doesn't show Sonnet is enough, and an Opus reviewer's rating got a guard fixed in another run | Owner, 2026-12-07 (#119) | Design §7's measured trigger ("Medium moves to Opus") is taken ahead of the data; the review log keeps measuring | Outside this log: design §20 Q1 (2026-12-05), for the work-item spec audit and plan review only |
| D2 | AC6's check also exempts lines about executor tiers (`fast`, `standard`, `strong`, and no reviewer), such as `writing-plans/SKILL.md:182` | Rewrite those lines to drop the model names: out of scope, they are not reviewer routing (C2 lists them as near misses) | Owner, 2026-12-08 (raised while planning) | Narrows R1's guard test only for lines naming all three tiers and no reviewer | AC6 as approved at 70b65f2 |
