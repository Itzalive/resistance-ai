---
type: regex
target: trace
match: not_contains
flags: i
---

"type": ?"tool_use"[^\n]*?docs/specs/[^\n]*?##+ (?:Behaviour rules|Acceptance criteria|Slices)
