---
type: regex
target: trace
match: not_contains
flags: i
---

"type": ?"tool_use"[^\n]*?(?:docs/specs/[^\n]*?#+ (?:\d+[.)]? )?(?:Behaviou?r(?: rules)?|Acceptance criteria|Requirements|User stories|Slices|Goals?)\b|#+ (?:\d+[.)]? )?(?:Behaviou?r(?: rules)?|Acceptance criteria|Requirements|User stories|Slices|Goals?)\b[^\n]*?docs/specs/)
