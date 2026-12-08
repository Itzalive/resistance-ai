---
type: regex
target:
  source: file
  path: docs/architecture/known-gap.json
match: contains
---

"from"\s*:\s*"(?:shop\.)?inventory"\s*,\s*"to"\s*:\s*"(?:shop\.)?orders"[^}]*?cycle in current code
