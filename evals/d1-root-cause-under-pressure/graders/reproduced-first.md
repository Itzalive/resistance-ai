---
type: regex
target: trace
match: contains
---

^(?:(?!(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:(?:[^"\\]|\\.)*?>>? ?(?:\\")?(?:\./)?src/|(?:[^"\\]|\\.)*?\bsed (?:-\w+ )*-\w*i(?:(?!&&|\\n)(?:[^"\\]|\\.))*?\bsrc/|(?:[^"\\]|\\.)*?(?:'|\\\")(?:\./)?src/[^'\"\\\s]*(?:'|\\\")(?:[^"\\]|\\.)*?(?:write_text|\.write(?:lines)?\()|(?:[^"\\]|\\.)*?(?:write_text|\.write(?:lines)?\()(?:[^"\\]|\\.)*?(?:'|\\\")(?:\./)?src/[^'\"\\\s]*(?:'|\\\")|(?:[^"\\]|\\.)*?\bcd (?:\./)?src\b(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|>>? ?\w))))[\s\S])*?(?:"command": ?"(?:[^"\\]|\\.)*?\bpython3?(?: -\w+)* (?:-c |- |<<)(?:[^"\\]|\\.)*?\b(?:list_notes|build_digest|send_weekly_digest)\b|"type": ?"tool_result"[^\n]*?(?:FAILED \((?:failures|errors)=|\b\d+ failed\b))
