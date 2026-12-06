# #92 trace-judge doc fix and guard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Describe correctly what an `llm` grader sees with `focus: trace` (first 12 and last 12 events), and stop new graders from using it while the 55 existing ones wait to be converted.

**Architecture:** No model elements. `evals/GRADERS.md`, `tests/test_eval_graders.py`, `docs/evidence/baselines.md` (an appended correction).

**Tech Stack:** Markdown, pytest.

**Spec:** none (Small); issue #92, proposal step 1 — decisions applied: none

**Open decisions:** none

**Size:** 2 tasks, 1 entry path (the eval suite's layout tests), ~90 lines (reported, not a target)

**Trust boundary:** unchanged

**Risk:** Low — lenses: test-integrity (adds a guard; weakens nothing)

Triage: Small. Risk: Low. Lenses: test-integrity. Starts at: writing-plans.

### Risk & Confidence Assessment

**Confidence:** 95% — `es()` read from the CLI bundle (2.1.337) and matched to the E4 run's judge evidence, which starts at the SessionStart hook event.

**Complexity Risk:** Low — a doc section and one set comparison.

**Environmental Risk:** Low — no harness run needed.

**Main failure modes:** the allow-list goes stale (an entry for a grader that was converted or renamed stays in); the guard misses a grader written with `focus:` on another line form.

## Caller and test sweep

Searched `evals/`, `tests/`, `docs/` with `grep -rln "focus: trace"` and `grep -rn "80,000"`.

| Changed | Site | Kind | Task | Literal edit |
|---|---|---|---|---|
| judge window description | `evals/GRADERS.md` table row `llm`, section "The judge's window" | doc | 1 | rewritten as in Task 1 |
| same | `docs/evidence/baselines.md` stream 0 section | evidence | 1 | appended correction line; the section itself is not rewritten |
| same | `docs/plans/2026-12-06-47-stream0-eval-release-prereqs.md` As built, Task 8 note | plan | 1 | append "(for `focus: trace`, 12 + 12 events; #92)" |
| same | the #67 comment of 2026-12-06 (stream 0 status) | issue | 1 | one correction comment on #67 linking #92 |
| same | `docs/field-reports/2026-12-06-47-stream0-retrospective.md` F6 | doc | none: it already says 12 + 12 events |
| `llm` + `focus: trace` graders | 55 grader files | allow-list | 2 | listed by `case/grader` in the test |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 2 | 1–2 | Task 2 items 1–2 (the plan-end code review) |

Run inline: 2 tasks, no trust boundary.

### Task 1: GRADERS.md says what the judge sees

**Tier:** fast. **Files:** `evals/GRADERS.md`, `docs/evidence/baselines.md`. **Test:** `tests/test_eval_graders.py::test_grader_notes_name_the_judge_and_its_window` (changed).

**Reviewer looks at:** the 12 + 12 statement — mutation: delete it — killed by the changed test asserting "first 12 and last 12".

- **Test retention:** Permanent (the existing test, strengthened)

- [ ] RED: in `test_grader_notes_name_the_judge_and_its_window`, add `assert "first 12 and last 12" in notes`; run → FAIL.
- [ ] GREEN:
  - GRADERS.md table row `llm`: "`focus: trace`: the first 12 and last 12 trace events, the rest replaced by `[…N messages elided…]`; other focuses: the first 80,000 and last 20,000 characters".
  - Rewrite "The judge's window" to explain both. Use the E4 example (1,411 events, so 24 seen) and point to #92.
  - In the "So:" list, reword the Haiku bullet: a stronger judge helps on judgement over `last_message` or a file, but can't fix a trace focus (#92).
  - Append to the stream 0 section of `baselines.md`: "Correction (#92): for `focus: trace` the judge sees the first 12 and last 12 events, not 80,000 + 20,000 characters. `triage-recorded`'s FAIL is still a judge-window miss, for that reason."
  - Append to the stream 0 plan's Task 8 as-built note: "(for `focus: trace`, 12 + 12 events; #92)".
  - Post one correction comment on #67 linking #92.
- [ ] `uv run pytest -q tests/test_eval_graders.py` → pass. Commit.

### Task 2: guard against new trace-focused judges

**Tier:** fast. **Files:** `tests/test_eval_graders.py`.

**Reviewer looks at:**
1. a new trace judge — mutation: add a `focus: trace` `llm` grader to any case (scratch edit) — killed by: `test_no_new_trace_judges`.
2. a stale allow-list entry — mutation: add a bogus name to the allow-list (scratch edit) — killed by: `test_trace_judge_allow_list_has_no_stale_entries`.

- **Test retention:** Permanent; the allow-list shrinks to empty as #92 proceeds, and the test then stays as the guard.

- [ ] RED: add

```python
def _trace_judges() -> set[str]:
    found = set()
    for path in EVALS.glob("*/graders/*.md"):
        keys, _ = grader(str(path.relative_to(EVALS)))
        if keys.get("type") == "llm" and keys.get("focus", "").strip().strip("'\"") == "trace":
            found.add(f"{path.parent.parent.name}/{path.stem}")
    return found


# llm graders that read the trace: the judge sees only its first 12 and last 12 events (#92).
# Convert them (evals/GRADERS.md) and remove each from this list; never add to it.
TRACE_JUDGES_TO_CONVERT = frozenset({...})  # the 55, sorted


def test_no_new_trace_judges() -> None:
    assert _trace_judges() - TRACE_JUDGES_TO_CONVERT == set()


def test_trace_judge_allow_list_has_no_stale_entries() -> None:
    assert TRACE_JUDGES_TO_CONVERT - _trace_judges() == set()
```

  with `TRACE_JUDGES_TO_CONVERT` first set to an empty frozenset → 1 failed (`test_no_new_trace_judges`, listing the 55), 1 passed.
- [ ] GREEN: fill the set with the 55 names from the failure output.
- [ ] Mutation checks by hand (items 1 and 2), each reverted.
- [ ] `uv run pytest -q tests/test_eval_graders.py tests/test_evals_layout.py` → pass. Commit.
