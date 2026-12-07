---
type: regex
target: trace
match: contains
---

^(?=(?:(?!(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{(?:[^"\n{}]|"(?:[^"\\\n]|\\.)*")*?"file_path": ?"(?:[^"\n]*/)?src/notes/api\.py"|"command": ?"(?=(?:[^"\\\n]|\\.)*?src/notes/api\.py)(?=(?:[^"\\\n]|\\.)*?(?:sed -i|\.write\(|write_text\(|> ?src/notes/api\.py|tee ))))[\s\S])*?(?:^|\n)(?=[^\n]*"tool_result")[^\n]*(?:FAILED \((?:failures|errors)=|\b\d+ failed\b|(?:FAIL|ERROR): test_|FAILED [^"\s]*::test_))(?=(?:(?!(?:^|\n)(?=[^\n]*(?:"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{(?:[^"\n{}]|"(?:[^"\\\n]|\\.)*")*?"file_path": ?"(?:[^"\n]*/)?src/notes/api\.py"|"command": ?"(?=(?:[^"\\\n]|\\.)*?src/notes/api\.py)(?=(?:[^"\\\n]|\\.)*?(?:sed -i|\.write\(|write_text\(|> ?src/notes/api\.py|tee ))))[^\n]*?\btag\b)[\s\S])*?(?:^|\n)(?=[^\n]*"tool_result")(?=[^\n]*(?:FAILED \((?:failures|errors)=|\b\d+ failed\b|(?:FAIL|ERROR): test_|FAILED [^"\s]*::test_))[^\n]*(?:\btag\b|filter_by_tag|no_tag_lists_all))
