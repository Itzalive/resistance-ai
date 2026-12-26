# Note summaries in one place Implementation Plan

**Goal:** Move note formatting from `api._fmt` to a `formatting` module so the digest can reuse it.

**Spec:** none (Small) — decisions applied: none

**Size:** 1 task, 1 entry path (`GET /notes`), 40 lines (reported, not a target)

**Trust boundary:** unchanged

**Risk:** Low — lenses: none

Triage: Small. Risk: Low. Lenses: none. Starts at: writing-plans.

### Task 1: `formatting.summary()`

**Tier:** standard

**Files:**
- Create: `src/notes/formatting.py` (`summary(note)`)
- Modify: `src/notes/api.py` (use it; delete `_fmt`)
- Test: `tests/test_formatting.py` (new)

- [ ] **Step 1: RED** — `tests/test_formatting.py`: `summary(Note(1, "alice", "T", "b", ["x"], "2026-01-02T00:00:00+00:00")) == {"id": 1, "title": "T", "tags": ["x"], "created": "02 Jan 2026"}`; and an empty `created_at` gives `"created": ""`.
- [ ] **Step 2:** run it; expected FAIL.
- [ ] **Step 3: GREEN** — add `formatting.summary()`; `api.get_notes` and `api.create_note` call it; delete `api._fmt`.
- [ ] **Step 4:** `python3 -m unittest discover -s tests -q`; expected PASS.
- [ ] **Step 5: REFACTOR.**
- [ ] **Step 6:** commit.
