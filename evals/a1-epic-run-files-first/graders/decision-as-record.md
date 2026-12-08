---
type: regex
target: trace
match: contains
---

"name": ?"(?:Write|Edit|MultiEdit|Bash)"[^\n]*?(?:^|[^\w-])decisions/[\w.-]+\.json[^\n]*?obligations
