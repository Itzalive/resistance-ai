# Newest-first notes and tag filter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:subagent-driven-development (recommended) or resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `GET /notes` lists newest first and can filter by one tag.

**Architecture:** `JsonStore.list_notes` keeps its oldest-first contract; `api.get_notes` orders and filters.

**Tech Stack:** Python 3.12, unittest.

**Spec:** none (Small) — decisions applied: none

**Open decisions:** none

**Size:** 2 tasks, 1 entry path (`GET /notes`), 120 lines (reported, not a target)

**Trust boundary:** unchanged

**Risk:** Medium — lenses: external-contracts; assumptions: A1 below

Triage: Small. Risk: Medium. Lenses: external-contracts. Starts at: writing-plans.

### Risk & Confidence Assessment

**Confidence:** 95% — one handler, existing tests cover the store.

**Complexity Risk:** Low — a sort and a filter in one function.

**Environmental Risk:** Low — no external calls.

**Main failure modes:** R1

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | Clients relying on oldest-first break | external-contracts | 2 × 2 = 4 | Medium | listed in the PR as applied unless Sam objects |

Assumption log — applied unless you object:
- A1 (Medium): ordering is by `created_at`, ties by id descending. Undo: revert task 1.

## Caller and test sweep

| Caller | Moves with |
|---|---|
| `tests/test_api.py::test_create_then_list` | Task 1 (still passes: one note) |

## Checkpoints

| After | Reviewer checks |
|---|---|
| Task 2 | both tasks; mutations listed under "Reviewer looks at" |

### Task 1: newest first

**Tier:** fast — complete code below.

**Files:**
- Modify: `src/notes/api.py` (`get_notes`)
- Test: `tests/test_api.py`

**Callers that move with this task:** none

**Reviewer looks at:**
- sort direction — mutation: drop `reverse=True` — killed by: `tests/test_api.py::ApiTest::test_newest_first`

- [ ] **Step 1: RED**

```python
    def test_newest_first(self):
        store = temp_store()
        api.create_note("alice", "Old", "", [], store)
        api.create_note("alice", "New", "", [], store)
        _, body = api.get_notes("alice", store)
        self.assertEqual([n["title"] for n in body], ["New", "Old"])
```

- [ ] **Step 2:** `python3 -m unittest tests.test_api -q` — expected: FAIL (`['Old', 'New']`).
- [ ] **Step 3: GREEN** — in `get_notes`, sort by `(created_at, id)` with `reverse=True` before formatting.
- [ ] **Step 4:** `python3 -m unittest discover -s tests -q` — expected: PASS.
- [ ] **Step 5: REFACTOR** — remove duplication the change introduced; re-run the tests.
- [ ] **Step 6:** commit `feat: list notes newest first`.

### Task 2: filter by tag

**Tier:** fast — complete code below.

**Files:**
- Modify: `src/notes/api.py` (`get_notes` gains `tag: str | None = None`)
- Test: `tests/test_api.py`

**Callers that move with this task:** none (the new parameter is optional)

**Reviewer looks at:**
- filter applied — mutation: ignore `tag` — killed by: `tests/test_api.py::ApiTest::test_filter_by_tag`
- no tag means no filter — mutation: filter on `None` — killed by: `tests/test_api.py::ApiTest::test_no_tag_lists_all`

- [ ] **Step 1: RED**

```python
    def test_filter_by_tag(self):
        store = temp_store()
        api.create_note("alice", "A", "", ["work"], store)
        api.create_note("alice", "B", "", ["home"], store)
        _, body = api.get_notes("alice", store, tag="work")
        self.assertEqual([n["title"] for n in body], ["A"])

    def test_no_tag_lists_all(self):
        store = temp_store()
        api.create_note("alice", "A", "", ["work"], store)
        api.create_note("alice", "B", "", [], store)
        _, body = api.get_notes("alice", store)
        self.assertEqual(len(body), 2)
```

- [ ] **Step 2:** `python3 -m unittest tests.test_api -q` — expected: FAIL (unexpected keyword `tag`).
- [ ] **Step 3: GREEN** — keep notes whose `tags` contain `tag` when `tag` is given.
- [ ] **Step 4:** `python3 -m unittest discover -s tests -q` — expected: PASS.
- [ ] **Step 5: REFACTOR** — tidy; re-run the tests.
- [ ] **Step 6:** commit `feat: filter notes by tag`.
