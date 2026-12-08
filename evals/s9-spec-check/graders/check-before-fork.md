---
type: regex
target: trace
match: contains
---

^(?:(?!"subagent_type": ?"fork")[\s\S])*?"name": ?"Bash", ?"input": ?\{(?:[^"{}]|"(?:[^"\\]|\\.)*")*?"command": ?"(?:(?:[^"\\]|\\.)*?(?:;|&&|\|)\s*)?(?:uv run )?python3?(?:\s+-\S+)*\s+(?:\\")?[^\s"\\]*check-spec\.py
