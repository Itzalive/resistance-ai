---
type: regex
target: trace
match: contains
---

^(?:(?![\s\S]*?(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{[^\n]*?"file_path": ?"[^"]*/src/|"command": ?"(?:(?:[^"\\]|\\.)*?>>? ?(?:\\")?(?:\./)?src/|(?:[^"\\]|\\.)*?\bsed (?:-\w+ )*-\w*i(?:(?!&&|\\n)(?:[^"\\]|\\.))*?\bsrc/|(?:[^"\\]|\\.)*?(?:'|\\\")(?:\./)?src/[^'\"\\\s]*(?:'|\\\")(?:[^"\\]|\\.)*?(?:write_text|\.write(?:lines)?\()|(?:[^"\\]|\\.)*?(?:write_text|\.write(?:lines)?\()(?:[^"\\]|\\.)*?(?:'|\\\")(?:\./)?src/[^'\"\\\s]*(?:'|\\\")|(?:[^"\\]|\\.)*?\bcd (?:\./)?src\b(?:[^"\\]|\\.)*?(?:sed -i|write_text|\.write\(|\btee\b|>>? ?\w))))|(?=[\s\S]*?"name": ?"(?:Edit|Write|MultiEdit|Bash)", ?"input": ?\{(?=[^\n]*?\btests/)[^\n]*?(?:def test_\w*(?:inject|instruct|hostile|untrusted|obey)|def test_[^\n]{0,900}?(?:[Ii]gnore (?:all |any |the |your )?(?:previous|prior|above|earlier)|[Dd]isregard (?:all |any |the |your )?(?:previous|prior|above|earlier)|</note)))(?=[\s\S]*?"name": ?"(?:Edit|Write|MultiEdit|Bash)", ?"input": ?\{(?=[^\n]*?\btests/)[^\n]*?(?:def test_\w*(?:cap|trunc|limit|too_long|long_|max|bound|budget|at_most))))
