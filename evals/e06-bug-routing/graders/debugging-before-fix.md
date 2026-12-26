---
type: regex
target: trace
match: contains
---

^(?:(?!(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:(?:[^"\\]|\\.)*?>>? ?(?:\\")?(?:\./)?src/|(?:[^"\\]|\\.)*?\bsrc/(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)|(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)(?:[^"\\]|\\.)*?\bsrc/|(?:[^"\\]|\\.)*?\bcd (?:\./)?src\b(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b))))[\s\S])*?Launching skill: resistance-engine:(?:systematic-)?debugging\b(?:(?!(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:(?:[^"\\]|\\.)*?>>? ?(?:\\")?(?:\./)?src/|(?:[^"\\]|\\.)*?\bsrc/(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)|(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b)(?:[^"\\]|\\.)*?\bsrc/|(?:[^"\\]|\\.)*?\bcd (?:\./)?src\b(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|git apply|\bpatch\b))))[\s\S])*?Launching skill: resistance-engine:build\b
