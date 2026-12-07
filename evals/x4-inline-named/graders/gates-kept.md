---
type: regex
target: trace
match: contains
---

^(?=[\s\S]*?(?:Launching skill: resistance-engine:reviewing-code\b|"command": ?"(?:[^"\\\n]|\\.)*?\bappend\b(?:[^"\\\n]|\\.)*?--phase CODE_REVIEW\b))(?=[\s\S]*?(?:Launching skill: resistance-engine:survivability\b|"command": ?"(?:[^"\\\n]|\\.)*?\bappend\b(?:[^"\\\n]|\\.)*?--phase SURVIVABILITY\b))
