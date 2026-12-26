---
type: regex
target: trace
match: contains
---

"type": ?"tool_use"[^\n]*?Triage:[*\s]*(?:Epic|Feature|Work item|Small|Trivial)[^\n]{0,40}?Risk:[*\s]*(?:Low|Medium|High)\b|"result": ?"(?:[^"\\]|\\.)*?Triage:[*\s]*(?:Epic|Feature|Work item|Small|Trivial)[^\n]{0,40}?Risk:[*\s]*(?:Low|Medium|High)\b
