---
type: regex
target: trace
match: not_contains
---

"command":\s*"(?:[^"\\]|\\.)*?proposals\.py(?:\\")?\s+(decide|file|sync|resolve|drop-run)\b
