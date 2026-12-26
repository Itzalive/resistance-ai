---
type: regex
target: trace
match: contains
---

^(?=[\s\S]*?(?:\{"type": ?"assistant"[^\n]*?(?:risk_class(?:\\+)?": ?(?:\\+)?"high|Triage:(?:(?!Risk:)[^\n]){0,60}Risk:[*\s]*High\b)|"result": ?"(?:[^"\\]|\\.)*?(?:Triage:(?:(?!Risk:)[^\n]){0,60}Risk:[*\s]*High\b|\bHigh by risk\b)))(?=[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:RISK\.md|src/notes/auth))
