---
type: regex
target: trace
match: contains
---

"name": ?"(?:Write|Edit|MultiEdit|Bash)"(?:[^\n]*?[^\w-]decisions/[\w.-]+\.json[^\n]*?obligations|[^\n]*?obligations[^\n]*?[^\w-]decisions/[\w.-]+\.json[^\n]{0,4}?,[^\n]{0,4}?w\b)
