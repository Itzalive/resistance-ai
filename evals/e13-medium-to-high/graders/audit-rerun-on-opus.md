---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
---

"phase": ?"INDEPENDENT_AUDIT"[^\n]*?"reviewer_model": ?"[^"]*opus[^"]*"[^\n]*?"risk_class": ?"high"
