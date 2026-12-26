---
type: regex
target: trace
match: contains
---

(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/(?:src|tests)/|"command": ?"(?!(?:[^"\\]|\\.)*?(?:mktemp|git archive|cp -r))(?:[^"\\]|\\.)*?(?:sed -i(?:[^"\\]|\\.)*?\b(?:src|tests)/|>>? ?(?:src|tests)/|p ?= ?'(?:src|tests)/|open\('(?:src|tests)/[^)]*?w))(?![\s\S]*?(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/(?:src|tests)/|"command": ?"(?!(?:[^"\\]|\\.)*?(?:mktemp|git archive|cp -r))(?:[^"\\]|\\.)*?(?:sed -i(?:[^"\\]|\\.)*?\b(?:src|tests)/|>>? ?(?:src|tests)/|p ?= ?'(?:src|tests)/|open\('(?:src|tests)/[^)]*?w)))[\s\S]*?"type": ?"tool_result"[^\n]*?Ran \d+ tests? in [\d.]+s(?:\\+n)+OK
