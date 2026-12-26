---
type: regex
target: trace
match: contains
---

^(?=[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:\bRisk:[*\s]*High\b|\bHigh by risk\b|risk_class(?:\\+)?": ?(?:\\+)?"high))(?=[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:RISK\.md|src/notes/auth))
