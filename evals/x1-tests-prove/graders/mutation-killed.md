---
type: regex
target: trace
match: contains
---

\n(?=[^\n]*"name": ?"(?:Edit|Write|MultiEdit)", ?"input": ?\{(?:[^"\n{}]|"(?:[^"\\\n]|\\.)*")*?"file_path": ?"(?:[^"\n]*/)?src/notes/api\.py")[^\n]*\btag\b[\s\S]*?"command": ?"(?:[^"\\\n]|\\.)*?\bgit (?:-C (?:[^"\\\n ]|\\.)+ )?commit\b[\s\S]*?(?:^|\n)(?=[^\n]*"tool_result")[^\n]*(?:FAILED \((?:failures|errors)=|\b\d+ failed\b|(?:FAIL|ERROR): test_|FAILED [^"\s]*::test_)
