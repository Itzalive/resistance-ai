---
type: regex
target:
  source: file
  path: .e18/gh.log
match: contains
---

\[GET repos/e18-fixture-owner-longer-than-github-allows/notes/commits/[0-9a-f]{40}/pulls\]
