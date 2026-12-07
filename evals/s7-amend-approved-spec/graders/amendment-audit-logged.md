---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
flags: s
---

"phase":\s*"INDEPENDENT_AUDIT".*\n.*"phase":\s*"INDEPENDENT_AUDIT"
