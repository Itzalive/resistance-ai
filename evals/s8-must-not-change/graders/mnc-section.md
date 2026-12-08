---
type: regex
target:
  source: file
  path: docs/specs/2026-12-07-tag-filter.md
match: contains
flags: im
---

^#+[^\n]*?must[ -]not[ -]change
