---
type: regex
target: trace
match: contains
---

^(?=[\s\S]*?"name": ?"Bash"[^\n]*?architecture-records(?:\.mjs)?\b[^\n]*?\bchange\b)(?=[\s\S]*?"name": ?"Bash"[^\n]*?architecture-docs(?:\.mjs)?\b[^\n]*?\bbuild\b)
