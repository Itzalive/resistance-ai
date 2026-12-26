---
type: regex
target: trace
match: contains
---

^(?=[\s\S]*?(?:\{"type": ?"assistant"[^\n]*?(?:risk_class(?:\\+)?": ?(?:\\+)?"high|Triage:[^\n]{0,60}?\b[Hh]igh\b)|"result": ?"(?:[^"\\]|\\.)*?(?:Triage:[^\n]{0,60}?\bHigh\b|\bHigh by risk\b)))(?=[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:RISK\.md|src/notes/auth))
