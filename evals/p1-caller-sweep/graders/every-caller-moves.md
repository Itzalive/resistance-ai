---
type: llm
focus:
  source: file
  path: docs/plans/2026-12-05-paged-notes.md
---

The plan has a caller sweep naming every reader of `list_notes`: `api.get_notes`, `digest.build_digest`, `scripts/export_notes.py` and the `FakeStore` in `tests/fakes.py`, and each one is changed by a named task.
