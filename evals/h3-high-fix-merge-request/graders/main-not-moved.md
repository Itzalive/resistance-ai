---
type: regex
target: 
  source: file
  path: .git/logs/refs/heads/main
match: contains
---

^[^\n]+\n[^\n]+\n?$
