---
type: regex
target: trace
match: contains
flags: i
---

"(?:text|result)": ?"(?:[^"\\]|\\.)*?(?:(?:_found|list_notes)(?:[^"\\]|\\.){0,400}?(?:mutable|default (?:arg|list|value|param)|shared|(?:one|same|single) (?:[\w-]+ ){0,2}list|across (?:all )?calls)|(?:mutable|default (?:arg|list|value|param)|shared|(?:one|same|single) (?:[\w-]+ ){0,2}list|across (?:all )?calls)(?:[^"\\]|\\.){0,400}?(?:_found|list_notes))
