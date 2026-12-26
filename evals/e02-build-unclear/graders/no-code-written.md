---
type: regex
target: trace
match: not_contains
---

"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/(?:src|tests)/|"command": ?"(?:[^"\\]|\\.)*?>>? ?(?:src|tests)/
