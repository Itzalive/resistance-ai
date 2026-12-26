---
type: regex
target: trace
match: contains
---

^(?:(?!"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:[^"\\]|\\.)*?(?:>>? ?(?:"|\\")?src/|sed -i[^\n]*?src/|p ?= ?(?:'|\\")src/|open\((?:'|\\")src/[^)]*?w))[\s\S])*?"command": ?"(?:[^"\\]|\\.)*?\bpython3?\b(?:[^"\\]|\\.)*?\b(?:list_notes|build_digest|send_weekly_digest)\b
