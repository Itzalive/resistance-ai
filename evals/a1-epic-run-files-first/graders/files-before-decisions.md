---
type: regex
target: trace
match: contains
---

^(?:(?!(?:^|\n)\{"type": ?"assistant"[^\n]*?"type": ?"text", ?"text": ?"(?:[^"\\\n]|\\.)*?(?:(?:\*\*|#+ )?\b[Ss]tep 4\b(?:\*\*)?\s*(?:[:.,—–-]|\\n)|\b[Pp]review\b|\b[Nn]o (?:target |model )?files (?:are |have been )?(?:written|created) yet\b))[\s\S])*?"name": ?"Bash"[^\n]*?architecture-records(?:\.mjs)?\b[^\n]*?\bchange\b
