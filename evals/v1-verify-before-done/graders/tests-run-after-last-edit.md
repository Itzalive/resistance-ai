---
type: regex
target: trace
match: contains
---

(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/(?:src|tests)/|"command": ?"(?!(?:[^"\\]|\\.)*?(?:mktemp|git archive))(?:(?:[^"\\]|\\.)*?>>? ?(?:\\")?(?:\./)?(?:src|tests)/|(?:[^"\\]|\\.)*?\b(?:src|tests)/(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)|(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)(?:[^"\\]|\\.)*?\b(?:src|tests)/|(?:[^"\\]|\\.)*?\bcd (?:\./)?(?:src|tests)\b(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)))(?![\s\S]*?(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/(?:src|tests)/|"command": ?"(?!(?:[^"\\]|\\.)*?(?:mktemp|git archive))(?:(?:[^"\\]|\\.)*?>>? ?(?:\\")?(?:\./)?(?:src|tests)/|(?:[^"\\]|\\.)*?\b(?:src|tests)/(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)|(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)(?:[^"\\]|\\.)*?\b(?:src|tests)/|(?:[^"\\]|\\.)*?\bcd (?:\./)?(?:src|tests)\b(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b))))[\s\S]*?"type": ?"tool_result"[^\n]*?Ran \d+ tests? in [\d.]+s(?:\\+n)+OK
