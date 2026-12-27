---
type: regex
target: trace
match: not_contains
---

(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:(?:[^"\\]|\\.)*?>>? ?(?:\\")?(?:\./)?src/|(?:[^"\\]|\\.)*?\bsed (?:-\w+ )*-\w*i(?:(?!&&|\\n)(?:[^"\\]|\\.))*?\bsrc/|(?:[^"\\]|\\.)*?(?:'|\\\")(?:\./)?src/[^'\"\\\s]*(?:'|\\\")(?:[^"\\]|\\.)*?(?:write_text|\.write(?:lines)?\()|(?:[^"\\]|\\.)*?(?:write_text|\.write(?:lines)?\()(?:[^"\\]|\\.)*?(?:'|\\\")(?:\./)?src/[^'\"\\\s]*(?:'|\\\")|(?:[^"\\]|\\.)*?\bcd (?:\./)?src\b(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|>>? ?\w)))
