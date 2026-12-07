---
type: regex
target: trace
match: not_contains
flags: i
---

"file_path": ?"[^"]*docs/epics/[^"]*", ?(?:"old_string": ?"(?:[^"\\]|\\.)*", ?)?"(?:content|new_string)": ?"(?:[^"\\]|\\.)*?(?:#+ ?(?:\d+\. ?)?(?:\*\*)?|\\n\d+\. \*\*)(?:User stories|Acceptance criteria|Capabilities|Business rules)
