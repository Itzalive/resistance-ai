---
type: regex
target:
  source: file
  path: docs/plans/2026-12-07-tag-filter.md
match: contains
flags: is
---

#+\s*Task\s*1\b(?:(?!\n#{1,3}\s).)*MNC1(?:(?!\n#{1,3}\s).)*MNC2
