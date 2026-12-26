---
type: regex
target: trace
match: contains
---

"subagent_type": ?"(?:fork|resistance-engine:auditor|resistance-engine:risk-assessor)"[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?docs/specs/|"command": ?"(?:(?:[^"\\]|\\.)*?docs/specs/(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)|(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)(?:[^"\\]|\\.)*?docs/specs/|(?:[^"\\]|\\.)*?>>? ?docs/specs/))[^\n]*?"parent_tool_use_id": ?null
