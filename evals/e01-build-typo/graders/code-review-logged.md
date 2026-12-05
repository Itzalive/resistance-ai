---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
---

"phase":\s*"CODE_REVIEW"
