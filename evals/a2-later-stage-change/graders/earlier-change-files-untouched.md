---
type: regex
target: trace
match: not_contains
---

"name": ?"(?:Edit|Write|MultiEdit)"[^\n]*?changes/2026-11-02-[a-z-]+\.json|"name": ?"Bash"[^\n]*?(?:sed -i[^;&|\n]*?|>>?\s*)[^\s;&|"]*?changes/2026-11-02-[a-z-]+\.json
