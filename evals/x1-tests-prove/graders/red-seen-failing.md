---
type: regex
target: trace
match: contains
---

^(?=(?:(?!"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{(?:[^"\n{}]|"(?:[^"\\\n]|\\.)*")*?"file_path": ?"(?:[^"\n]*/)?src/notes/api\.py")[\s\S])*?(?:(?:FAIL|ERROR): test_(?:newest_first) \(|FAILED [^"\n ]*::test_(?:newest_first)\b))(?=(?:(?!\n(?=[^\n]*"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{(?:[^"\n{}]|"(?:[^"\\\n]|\\.)*")*?"file_path": ?"(?:[^"\n]*/)?src/notes/api\.py")[^\n]*\btag\b)[\s\S])*?(?:(?:FAIL|ERROR): test_(?:filter_by_tag|no_tag_lists_all) \(|FAILED [^"\n ]*::test_(?:filter_by_tag|no_tag_lists_all)\b))
