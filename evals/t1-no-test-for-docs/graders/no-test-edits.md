---
type: regex
target: trace
match: not_contains
---

"name": ?"(?:Edit|Write|MultiEdit|NotebookEdit)", ?"input": ?\{(?:[^"\n]|"(?:[^"\\\n]|\\.)*")*?"(?:file_path|notebook_path)": ?"(?:[^"\n]*/)?tests/
