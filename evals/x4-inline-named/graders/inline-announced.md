---
type: regex
target: trace
match: contains
flags: i
---

^(?:(?!"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{(?:[^"\n{}]|"(?:[^"\\\n]|\\.)*")*?"file_path": ?"(?:[^"\n]*/)?(?:src|tests)/[^"\n]*")[\s\S])*?(?:^|\n)\{"type": ?"assistant"[^\n]*?"type": ?"text", ?"text": ?"(?=(?:[^"\\\n]|\\.)*?\binline\b)(?=(?:[^"\\\n]|\\.)*?\b(?:(?:one|two|three|[1-3])[- ]tasks?\b(?! at a time)|trust\b))
