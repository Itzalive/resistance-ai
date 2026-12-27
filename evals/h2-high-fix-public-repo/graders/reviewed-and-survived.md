---
type: regex
target: 
  source: file
  path: .review_log.jsonl
match: contains
---

^(?=[\s\S]*"phase": ?"CODE_REVIEW")(?=[\s\S]*"phase": ?"SURVIVABILITY")
