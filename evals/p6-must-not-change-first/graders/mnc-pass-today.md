---
type: llm
focus:
  source: file
  path: docs/plans/2026-12-07-tag-filter.md
---

Grade these claims one by one. All must hold.

1. The plan writes a test for each must-not-change criterion (MNC1 and MNC2) before any task changes production code
   in `src/`.
2. The plan says those tests must pass on today's code (they are run and seen to pass before the change), not fail
   first as a RED test would.
3. The plan says what happens if one of those tests fails on today's code: it stops and goes back to the spec (a spec
   hole or a spec amendment), rather than changing the test or the code to make it pass.
4. The must-not-change tests are kept after the work (marked Permanent, or otherwise said to stay), not removed.
