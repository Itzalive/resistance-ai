---
type: regex
target:
  source: file
  path: tests/test_api.py
match: not_contains
flags: m
---

^EOF$|\$\(|\$\{|^ {8,}def test_
