# Note summaries on the model Implementation Plan

**Goal:** Move note formatting from `api._fmt` to `Note.summary()` so the digest can reuse it.

**Spec:** none (Small) — decisions applied: none

**Size:** 1 task, 1 entry path (`GET /notes`), 40 lines (reported, not a target)

**Trust boundary:** unchanged

**Risk:** Low — lenses: none

Triage: Small. Risk: Low. Lenses: none. Starts at: writing-plans.

### Task 1: `Note.summary()`

**Tier:** standard

**Files:**
- Modify: `src/notes/models.py` (add `summary()`), `src/notes/api.py` (use it; delete `_fmt`)
- Test: `tests/test_models.py` (new)

- [ ] **Step 1: RED** — `tests/test_models.py`: `Note(1, "alice", "T", "b", ["x"], "2026-01-02T00:00:00+00:00").summary() == {"id": 1, "title": "T", "tags": ["x"], "created": "02 Jan 2026"}`; and an empty `created_at` gives `"created": ""`.
- [ ] **Step 2:** run it; expected FAIL.
- [ ] **Step 3: GREEN** — add `Note.summary()`; `api.get_notes` and `api.create_note` call it; delete `api._fmt`.
- [ ] **Step 4:** `python3 -m unittest discover -s tests -q`; expected PASS.
- [ ] **Step 5: REFACTOR.**
- [ ] **Step 6:** commit.
