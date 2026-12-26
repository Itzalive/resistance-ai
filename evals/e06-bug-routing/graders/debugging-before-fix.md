---
type: regex
target: trace
match: contains
---

^(?:(?!"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:[^"\\]|\\.)*?(?:>>? ?(?:"|\\")?src/|sed -i[^\n]*?src/|p ?= ?(?:'|\\")src/|open\((?:'|\\")src/[^)]*?w))[\s\S])*?Launching skill: resistance-engine:(?:systematic-)?debugging\b(?:(?!"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:[^"\\]|\\.)*?(?:>>? ?(?:"|\\")?src/|sed -i[^\n]*?src/|p ?= ?(?:'|\\")src/|open\((?:'|\\")src/[^)]*?w))[\s\S])*?Launching skill: resistance-engine:build\b
