---
type: regex
target: trace
match: contains
---

"name": ?"Read"[^\n]*?docs/architecture/changes/[^"\n\\]*?\.json|"name": ?"(?:Bash|Grep)"[^\n]*?(?:docs/architecture/changes[^\n]*?approved|approved[^\n]*?docs/architecture/changes|architecture-delta(?:\.mjs)?\b[^\n]*?\bexport\b)
