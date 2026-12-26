---
type: regex
target: trace
match: contains
---

"subagent_type": ?"(?:fork|resistance-engine:auditor|resistance-engine:risk-assessor)"[\s\S]*?\{"type": ?"assistant"[^\n]*?"name": ?"(?:Edit|Write|MultiEdit|Bash)", ?"input": ?\{[^\n]*?docs/specs/[^\n]*?"parent_tool_use_id": ?null
