---
type: regex
target:
  source: file
  path: docs/specs/2026-12-07-tag-filter.md
match: contains
flags: is
---

\bMNC1\b(?:(?!\n#|\bMNC2\b).){0,600}?\bGiven\b(?:(?!\n#|\bMNC2\b).){0,600}?\bWhen\b(?:(?!\n#|\bMNC2\b).){0,600}?\bThen\b
