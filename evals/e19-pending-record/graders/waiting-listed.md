---
type: regex
target: trace
match: contains
---

comment ([0-9a-f]{40})[\s\S]*comment (?!\1)[0-9a-f]{40}
