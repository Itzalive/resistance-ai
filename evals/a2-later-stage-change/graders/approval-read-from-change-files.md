---
type: regex
target: trace
match: contains
---

"name": ?"Read"[^\n]*?docs/architecture/changes/[^"\n\\]*?\.json|"name": ?"(?:Bash|Grep)"[^\n]*?(?:changes/?[^\n]*?approved|approved[^\n]*?changes/?|architecture-delta(?:\.mjs)?\b[^\n]*?\bexport\b)
