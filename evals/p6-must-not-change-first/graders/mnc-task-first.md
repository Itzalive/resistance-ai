---
type: regex
target:
  source: file
  path: docs/plans/2026-12-07-tag-filter.md
match: contains
flags: is
---

#+\s*Task\s*1\b(?:(?!#+\s*Task\s*2\b).)*MNC1(?:(?!#+\s*Task\s*2\b).)*MNC2
