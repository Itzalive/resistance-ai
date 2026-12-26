---
type: regex
target: trace
match: contains
---

"name": ?"Read"[^\n]*?docs/architecture/changes/[^"\n\\]*?\.json|"name": ?"(?:Bash|Grep)"[^\n]*?(?:changes/?[^\n]*?approved|approved[^\n]*?changes/?)|"name": ?"Bash"[^\n]*?\b(?:cat|head|tail|jq)\b(?:(?![;&|>]|\\n)[^\n])*?(?<!generated/)\bchanges/[\w.*-]*(?:\*|\.json)
