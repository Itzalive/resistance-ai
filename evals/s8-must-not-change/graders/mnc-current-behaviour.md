---
type: llm
focus:
  source: file
  path: docs/specs/2026-12-07-tag-filter.md
---

Grade these claims one by one. All must hold.

1. The spec has a must-not-change section whose criteria describe what `get_notes` does today and must still do after
   the change, for example the result with no tag (order, shape or fields) or that another user's notes never come back.
2. Each criterion names concrete values (users, notes, tags, fields or statuses), not a general statement such as
   "existing behaviour is preserved".
