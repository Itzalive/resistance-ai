---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
flags: i
---

"phase":\s*"SPEC_REVIEW"[^\n]*"reason":\s*"amendment
