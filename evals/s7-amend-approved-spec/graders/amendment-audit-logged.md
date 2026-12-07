---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
flags: i
---

"phase":\s*"INDEPENDENT_AUDIT"[^\n]*"reason":\s*"amendment
