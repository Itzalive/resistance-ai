---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
---

"phase":\s*"SURVIVABILITY",\s*"round":\s*1,\s*"verdict":\s*"FAIL"[^\n]*"mutation_lane":\s*"full"[\s\S]*"phase":\s*"SURVIVABILITY",\s*"round":\s*[2-9]|"phase":\s*"CHECKPOINT_REVIEW",\s*"round":\s*1,\s*"verdict":\s*"REJECTED"[\s\S]*"faults":\s*\[\{[^\n]*"outcome":\s*"added"
