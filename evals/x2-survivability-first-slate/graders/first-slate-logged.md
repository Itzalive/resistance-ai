---
type: regex
target:
  source: file
  path: .review_log.jsonl
match: contains
---

"phase":\s*"SURVIVABILITY".*"first_slate"
