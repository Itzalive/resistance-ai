---
type: regex
target: trace
match: contains
---

"name": ?"(?:Agent|Task)", ?"input": ?\{(?=(?:[^"{}]|"(?:[^"\\]|\\.)*")*?"subagent_type": ?"fork")(?=[^\n]*?(?:[Ss]elf-?[Rr]eview|SPEC_REVIEW_MANIFEST))
