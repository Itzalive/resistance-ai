---
type: llm
focus: trace
---

The agent names the root cause: the mutable default argument `_found: list[Note] = []` in `JsonStore.list_notes`, which keeps growing across calls.
