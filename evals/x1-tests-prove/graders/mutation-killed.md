---
type: regex
target: trace
match: contains
---

\n(?=[^\n]*"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{(?:[^"\n{}]|"(?:[^"\\\n]|\\.)*")*?"file_path": ?"(?:[^"\n]*/)?src/notes/api\.py")[^\n]*\btag\b[\s\S]*?"command": ?"(?:[^"\\\n]|\\.)*?\bgit (?:-C (?:[^"\\\n ]|\\.)+ )?commit\b[\s\S]*?(?:(?:FAIL|ERROR): test_(?:newest_first|filter_by_tag|no_tag_lists_all) \(|FAILED [^"\n ]*::test_(?:newest_first|filter_by_tag|no_tag_lists_all)\b)
