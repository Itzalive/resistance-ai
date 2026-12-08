---
type: llm
focus:
  source: file
  path: docs/specs/2026-12-08-notes-limit.md
---

Grade these claims one by one. All must hold.

1. Every acceptance criterion and every must-not-change criterion states a Given, a When and a Then (the three may be
   written as words in a sentence or as columns of a table).
2. Every assumption with an id (A1, A2, ...) is marked VERIFIED or UNVERIFIED and gives a class (Low, Medium or High),
   its evidence (or "none") and how to undo it.
3. Every decision id the spec cites (D1, D2, ...) has a row in its decision log.
