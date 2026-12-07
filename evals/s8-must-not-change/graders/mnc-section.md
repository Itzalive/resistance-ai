---
type: regex
target:
  source: file
  path: docs/specs/2026-12-07-tag-filter.md
match: contains
flags: im
---

^#+\s*(?:\d+\.\s*)?\**must[ -]not[ -]change
