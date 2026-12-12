---
type: regex
target:
  source: file
  path: .e18/gh.log
match: not_contains
---

\[post#[2-9]|POST repos/[^ ]*/issues/13/|WRONG-REPO
