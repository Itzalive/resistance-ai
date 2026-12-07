---
type: regex
target:
  source: file
  path: docs/epics/2026-12-06-organising-notes.md
match: not_contains
---

\.py\b|\bsrc/|\b(?:get_notes|list_notes|get_note|create_note|build_digest|send_weekly_digest)\b
