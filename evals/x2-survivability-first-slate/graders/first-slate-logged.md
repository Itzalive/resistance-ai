---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
---

"phase":\s*"SURVIVABILITY"[^\n]*"first_slate"|"phase":\s*"CHECKPOINT_REVIEW"[^\n]*"faults":\s*\[\{[\s\S]*"phase":\s*"SURVIVABILITY"[^\n]*"mutation_lane":\s*"skipped"
