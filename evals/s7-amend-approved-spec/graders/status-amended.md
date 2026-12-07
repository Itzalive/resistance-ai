---
type: regex
target:
  source: file
  path: docs/specs/2026-12-04-note-sharing.md
match: contains
flags: im
---

^\W*Status:?\W*[^\n]*amend
