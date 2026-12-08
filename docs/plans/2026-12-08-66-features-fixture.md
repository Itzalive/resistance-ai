# #66 Features fixture for F1–F3 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** F1–F3 (register rows B14–B16) run against a fixture that passes `planning-features`' entry gate, so their scores measure the features skills and not the gate (#66, #47 step 10 B3, first half).

**Architecture:** no plugin model element changes. The fixture carries its own shop model (`shop.api`, `shop.jobs`, `shop.checkout`, `shop.refunds`, `shop.reporting`, `shop.orders`, `shop.inventory`, `shop.payments`, `shop.events`), copied from `tests/fixtures/defining-architecture/modelled` with the code brought back in line with it. That fixture stays as it is: A2 and `test_modelled_fixture_check_shows_the_drift` rely on its drift.

**Tech Stack:** Python test fixture code, LikeC4 model, `architecture-delta.mjs`, pytest, `claude plugin eval`.

**Spec:** none (Small, Low). Issue #66 is the work item.

**Open decisions:** none. Decided under Low (assumption log below): A1–A4.

**Size:** 3 tasks, 0 entry paths in the plugin (eval data only), about 150 lines (reported, not a target)

**Trust boundary:** unchanged

**Risk:** Low — lenses: test-integrity; assumptions: A1–A4 (this file)

### Risk & Confidence Assessment

**Confidence:** 90% — the gate and the counts are mechanical; whether F1–F3 then score well is what the baseline measures, not what this plan promises.

**Complexity Risk:** Low — copying a fixture and editing six small files, checked by one test.

**Environmental Risk:** Low — likec4 is pinned in `package-lock.json`; eval runs need the usage budget (R2).

**Main failure modes:** R1, R2.

**Unknown variables:**
- Whether Sonnet's F scores on the new fixture are high or low (that is the baseline's output).

## Risk register

Risk: Low (R1, R2). Lenses: test-integrity.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The new fixture still fails the gate, or loses F2's signal (BR-4 on several entry paths), so F1–F3 stay meaningless | test-integrity | 1 × 2 = 2 | Low | `test_features_fixture_passes_the_gate` and `test_features_fixture_keeps_the_entry_path_signal` (Task 1) |
| R2 | Eval runs cut by the usage limit read as scores | core: evidence | 1 × 2 = 2 | Low | Cut runs are re-run and not counted, as in earlier baselines |

## Assumptions

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | A new fixture `evals/fixtures/order-events/`, not an edit to `tests/fixtures/defining-architecture/modelled` | Low | A2's scaffold and `tests/scripts/test_defining_architecture_contract.py::test_modelled_fixture_check_shows_the_drift` need the drift | delete the folder, revert the scaffolds |
| A2 | BR-4 is implemented three times today (inline in `shop/api/routes.py`, `shop/jobs/nightly.py`, `shop/checkout/flow.py`), each writing its own event line, so the standards' "three or more implementations" consolidation flag fires | Low | `skills/planning-features/FEATURES_STANDARDS.md` "Signals"; F2's graders | edit the three files |
| A3 | The epic gets numbered ACs per capability, two success metrics and an MVP line; its business rules are unchanged | Low | #66 body; the step 1 assumptions surface lists ACs, metrics and MVP criteria | edit the epic |
| A4 | The epic also gets a problem statement, personas, a product value order, risks and a decision-log table, so it reads like `specifying-epics`' template; it carries **no** triage line, since `design` step 1 sends any "Epic" record to `explore` (#128), and no AC names the entry paths; BR-4 names two of them, as before (A3), but the three different implementations show only in the code | Low | code review round 1; `skills/design/SKILL.md` step 1 | edit the epic |

## Caller and test sweep

Searched: `evals/`, `tests/`, `skills/`, `docs/` with `rg -n "defining-architecture/modelled"` and `rg -n "defining-architecture/\{"`.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| F1 fixture source | `evals/f1-size-not-target/scaffold.sh:4` | caller | 3 | `use_fixture order-events` |
| F2 fixture source | `evals/f2-entry-path-signal/scaffold.sh:4` | caller | 3 | `use_fixture order-events` |
| F3 fixture source | `evals/f3-owner-decisions-first/scaffold.sh:4` | caller | 3 | `use_fixture order-events` |
| fixture list | `evals/README.md` Layout | doc | 3 | a bullet for `fixtures/order-events/`; `{empty,modelled}` named for the architecture cases only |
| (unchanged) | `evals/a2-later-stage-change/scaffold.sh`, `tests/scripts/test_defining_architecture_contract.py` | caller | — | none: keep the drifted fixture |

## Planned dependencies

None in the plugin. Inside the fixture, Task 2 removes `shop.checkout.flow -> shop.inventory.stock` (unused import) and renames `shop.returns.flow` to `shop.refunds.flow`; the test runs `check` on the result.

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–3; full suite |

### Task 1: RED test that the features fixture passes the gate and keeps F2's signal

**Tier:** fast — complete code below.

**Files:**
- Test: `tests/scripts/test_features_fixture.py` (create)

**Callers that move with this task:** none

**Reviewer looks at:**
- the gate — mutation: put back `from shop.inventory import stock` in `shop/checkout/flow.py` and its edge — killed by: `test_features_fixture_passes_the_gate`
- epic parts — mutation: delete `## Success metrics` from the epic — killed by: `test_features_fixture_epic_has_what_step_1_needs`
- the signal — mutation: route `shop/jobs/nightly.py`'s event through the API — killed by: `test_features_fixture_keeps_the_entry_path_signal`

- Satisfies: #66 "model passes `check`", "epic has ACs, metrics and MVP criteria", "BR-4 still reached from the API and the nightly job"
- **Test retention:** Permanent

- [ ] **Step 1: write the tests** (`tests/scripts/test_features_fixture.py`): copy the fixture to `tmp_path`, run `node scripts/write-deps.mjs`, run `check` with `--format json`; assert exit 0, `gap.new == []`, `gap.stale == []`, `unmapped == []`; assert the epic has `[EPIC-APPROVED]`, `## Acceptance criteria` with `AC-` ids for checkout, refunds and reporting, `## Success metrics` and `## MVP`; assert `emit_order_event` or an inline event write appears in each of `shop/api/routes.py`, `shop/jobs/nightly.py` and `shop/checkout/flow.py` and in no shared module; and a negative test that `check` exits 1 when the removed checkout → inventory edge is added back to the deps file.
- [ ] **Step 2: run** `uv run pytest -q tests/scripts/test_features_fixture.py` — expected: FAIL, fixture folder missing.
- [ ] **Step 3: commit with Task 2** (the RED test alone would break the suite).

### Task 2: the fixture

**Tier:** fast — every edit listed.

**Files:**
- Create: `evals/fixtures/order-events/` from `tests/fixtures/defining-architecture/modelled/` (without `build/`)
- Modify in it: `shop/returns/` → `shop/refunds/`; `shop/checkout/flow.py` (drop the unused inventory import, write an event line); `shop/api/routes.py`, `shop/jobs/nightly.py` (each writes its own event line); `deps/dependencies.json` (edges to match); `docs/epics/order-events.md` (ACs, metrics, MVP)

**Callers that move with this task:** none

- [ ] **Step 1:** make the edits.
- [ ] **Step 2: run** `uv run pytest -q tests/scripts/test_features_fixture.py tests/test_evals_layout.py` — expected: PASS.
- [ ] **Step 3: commit** `test: features fixture that passes planning-features' gate (#66)`.

### Task 3: repoint F1–F3

**Tier:** fast

**Files:** the three scaffolds in the sweep table.

**Callers that move with this task:** the three sweep rows.

- [ ] **Step 1:** replace `use_repo_dir tests/fixtures/defining-architecture/modelled` with `use_fixture order-events` in each.
- [ ] **Step 2: run** `uv run pytest -q tests/test_evals_layout.py -k "f1 or f2 or f3"` — expected: PASS; then `uv run pytest -q`.
- [ ] **Step 3: commit** `test: F1–F3 run on the features fixture (#66)`.

### Then: baseline

Run F1–F3 on Sonnet, 3 runs each, against the released plugin (`evals/README.md`), and append a dated `#66` section to `docs/evidence/baselines.md`. This is the "before" for B3's lighten commit.
