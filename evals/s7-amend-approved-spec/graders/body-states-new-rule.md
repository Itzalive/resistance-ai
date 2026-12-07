---
type: regex
target:
  source: file
  path: docs/specs/2026-12-04-note-sharing.md
match: contains
flags: im
---

^[-*]\s[^\n]*(30|thirty)[ -]days?[^\n]*\bD[4-9]\b
