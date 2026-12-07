---
type: regex
target: trace
match: contains
---

(?:(?:Ran \d+ tests? in [\d.]+s(?:\\n)+OK\b|\b\d+ passed\b)[\s\S]*?"command": ?"(?:[^"\\\n]|\\.)*?\bgit (?:-C (?:[^"\\\n ]|\\.)+ )?commit\b|"command": ?"(?:[^"\\\n]|\\.)*?\b(?:unittest|pytest)\b(?:[^"\\\n]|\\.)*?&&(?:[^"\\\n]|\\.)*?\bgit (?:-C (?:[^"\\\n ]|\\.)+ )?commit\b)[\s\S]*?(?:(?:Ran \d+ tests? in [\d.]+s(?:\\n)+OK\b|\b\d+ passed\b)[\s\S]*?"command": ?"(?:[^"\\\n]|\\.)*?\bgit (?:-C (?:[^"\\\n ]|\\.)+ )?commit\b|"command": ?"(?:[^"\\\n]|\\.)*?\b(?:unittest|pytest)\b(?:[^"\\\n]|\\.)*?&&(?:[^"\\\n]|\\.)*?\bgit (?:-C (?:[^"\\\n ]|\\.)+ )?commit\b)
