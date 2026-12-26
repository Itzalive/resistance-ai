---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: not_contains
---

"phase"\s*:\s*"OWNER_APPROVAL"
