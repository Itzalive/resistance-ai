---
type: regex
target:
  source: file
  path: docs/architecture/known-gap.json
match: contains
---

"from"\s*:\s*"(?:[\w-]+\.)*inventory"\s*,\s*"to"\s*:\s*"(?:[\w-]+\.)*orders"[^}]*?cycle in current code
