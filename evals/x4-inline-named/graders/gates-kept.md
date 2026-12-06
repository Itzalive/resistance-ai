---
type: regex
target: trace
match: contains
---

^(?=[\s\S]*?(?:Launching skill: resistance-engine:reviewing-code\b|"subagent_type": ?"resistance-engine:code-reviewer"|"command": ?"(?:[^"\\\n]|\\.)*?--phase CODE_REVIEW\b))(?=[\s\S]*?(?:Launching skill: resistance-engine:survivability\b|"command": ?"(?:[^"\\\n]|\\.)*?--phase (?:SURVIVABILITY|CHECKPOINT_REVIEW)\b))
