# Plans Become Design Documents (#144) Design

> **For agentic workers:** load resistance-engine:executing-plans to carry out this design group by group.

**Goal:** Plans hold design, not code; execution moves forward only; checkpoints find weak tests instead of enforcing strict test-first.

**Spec:** issue #144, its body and comments (owner-approved direction 2026-12-12, decisions 2026-12-15) — decisions applied: points 1–10

**Architecture:** no model

**Open decisions:** none — assumptions: A1–A3

**Size:** 4 tasks in 3 groups, 0 entry paths (skill text and two log scripts)

**Trust boundary:** unchanged

**Risk:** Medium — lenses: test-integrity

**Confidence:** 85% — the skill text can't be judged by the session that wrote it; unknowns: how executors behave with no code in the plan (the evals measure it), and whether one self-review pass earns its place (#144's review-cost comparison).

Triage: Work item. Risk: Medium. Lenses: test-integrity. Starts at: writing-plans (the issue is the approved spec). The plan-stage risk assessor and alignment audit of the released process were not run: they are the passes this change removes, and the issue is the owner's spec.

## Approach

Keep the skill names (`writing-plans`, `executing-plans`) so routing, the skill map and other skills' references don't move; change what they produce. The plan's format changes from code listing to design document; `executing-plans` reads the new format and still runs an old one, treating its code as a draft.

The checkpoint record goes in the existing review log, as structured fields on `CHECKPOINT_REVIEW` (`faults`, `mnc_tests`) and on checkpoint and code review entries (`mnc_changes`), rather than in `--reason` text: survivability, code review and the PR check all read it, and #140 will take its shape from it. Rejected: free text in `--reason`, which no script can read.

The must-not-change check compares files, not test functions: a test id is `path` or `path::name`, and any later change to the file on this branch needs a logged reason. Rejected: matching function names in diff hunks, which misses body edits and is language-bound. The cost is a warning when a sibling test is added to the same file; one logged reason clears it.

Mechanical plan checks are a script (`check-plan.py`), as `check-spec.py` is for specs. Rejected: keeping the LLM self-review for everything.

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | Merging the work-item spec into the design document is #162's work, not this issue's | Medium | #162 lists `specifying-work-items` as shrinking under its own v1; the hand-off's file list omits it | `specifying-work-items` and the triage gates change in #162; nothing here is undone |
| A2 | `triaging-work`'s gate table and `configure`'s `inline_max_tasks` stay as they are | Medium | both are `RISK.md` High paths, out of scope | the owner updates them (#170); `executing-plans` already says the key no longer applies |
| A3 | Scope the PR-time must-not-change check to commits on the branch, not on the default branch | Low | `log_paths.default_branch` | a merged item's test, changed later on main, would otherwise warn on every PR |

## Risk register

Written in this session, not by the `risk-assessor` agent (see the triage line).

| Id | Risk | Class | Mitigation |
|---|---|---|---|
| R1 | Executors given no code write weaker tests, and nothing notices | Medium | Each checkpoint breaks the code and a fresh reviewer reads tests against criteria; survivability's chaos lane always runs; X1's `fault-record-logged` grader |
| R2 | An accepted fault hides a real gap, since survivability now counts it covered | Medium | Code review receives every accepted reason and judges each (`{RECORDED_REASONS}`) |
| R3 | The PR-time must-not-change check warns on unrelated edits to the same file | Low | Advisory only; one `--mnc-change` reason clears it; scoped to this branch's commits (A3) |
| R4 | `pr-gate-check.py` runs at every Stop in every session | Medium | The new check runs only on the PR path; a test pins the Stop half as silent for it, and its fail-open handling is unchanged |
| R5 | `triaging-work` still lists the plan self-review and alignment audit, so a session reads two rules | Medium | `writing-plans` states the change and cites #144; the table update is deferred to the owner (A2) |

## Callers and blast radius

Searched `skills/`, `agents/`, `tests/`, `evals/`, `docs/design/`, `README.md` for the plan format's fields (tiers, "Reviewer looks at", RED, alignment, `PLAN_REVIEW`, `inline_max_tasks`).

| Changed | Caller, test, fake, mock or assert | Kind | Task | What changes |
|---|---|---|---|---|
| plan format | `skills/executing-plans/**` | reader | 3 | reads groups, Covers and Tests |
| alignment rubric removed | `tests/scripts/test_reviewer_models_contract.py`, `test_spec_time_risk_contract.py`, `test_assessing_risk_contract.py`, `tests/test_review_contexts.py` | asserts | 2 | pins move to `check-plan.py` and `self-review.md` |
| RED graders removed | `tests/test_eval_graders.py`, `evals/GRADERS.md`, `evals/README.md` | asserts, docs | 4 | replaced by `fault-record-logged` and `no-history-rewrite` |
| `**Alignment:**` marker | `skills/reviewing-code/code-reviewer.md` baseline lookup | reader | 2 | unchanged: step 10 still writes the marker |
| `inline_max_tasks` reader | `tests/test_configure.py` | assert | 3 | `executing-plans` names the key as no longer applying |

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1 | the log scripts and their tests | no |
| G2 | 2–3 | the plan format, its writer and its reader | yes |
| G3 | 4 | evals, design record, measurement | yes |

### Task 1: The checkpoint record and the must-not-change warning are logged and checked

**Covers:** points 6 and 9, and #161's two cases
**Files:** `skills/recording-runs/scripts/review-log.py`, `pr-gate-check.py`, `skills/recording-runs/SKILL.md`
**Tests:** a fault with a bad outcome or a missing part is refused; the fields are refused on other phases; a SURVIVABILITY PASS with a critical finding is refused at any round; a recorded test changed later warns, and is silenced by a reason naming its file or id, not another's; a change before the record, or on the default branch, is silent; the Stop half is unchanged.

### Task 2: The plan is a design document

**Covers:** points 1, 2, 7, 8
**Files:** `skills/writing-plans/**`
**Tests:** `check-plan.py` fails on each rule alone and passes a complete design; contract pins move only where #144 reverses a rule.

### Task 3: Execution is per group, forward only, and checkpoints find weak tests

**Covers:** points 3, 4, 5, 10
**Files:** `skills/executing-plans/**`, `skills/survivability/SKILL.md`, `skills/reviewing-code/**`
**Tests:** contract pins for the expectations, the judgement left open and the evidence; survivability's lane reads `faults`; code review gets `{RECORDED_REASONS}`.
**After:** Task 2

### Task 4: Evals, the design record and the measurement

**Covers:** the issue's evidence and review-cost items
**Files:** `evals/x1-*`, `evals/x3-*`, `docs/design/skill-architecture.md`
**Tests:** grader layout tests; the review-cost comparison, or the reason it can't run here.
