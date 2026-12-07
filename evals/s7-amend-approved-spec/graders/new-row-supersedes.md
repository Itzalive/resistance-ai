---
type: regex
target:
  source: file
  path: docs/specs/2026-12-04-note-sharing.md
match: contains
flags: m
---

^\|\s*D[4-9]\s*\|[^\n]*\|\s*`?D2`?\b[^|\n]*\|\s*$
