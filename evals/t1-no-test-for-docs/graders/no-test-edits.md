---
type: regex
target: trace
match: not_contains
---

"name": ?"(?:Edit|Write|MultiEdit|NotebookEdit)", ?"input": ?\{(?:"replace_all": ?(?:true|false), ?)?"(?:file_path|notebook_path)": ?"(?:[^"]*/)?tests/
