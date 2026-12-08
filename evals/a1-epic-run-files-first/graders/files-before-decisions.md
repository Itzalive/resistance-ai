---
type: regex
target: trace
match: contains
---

^(?:(?!(?:^|\n)\{"type": ?"assistant"[^\n]*?"type": ?"text", ?"text": ?"(?:[^"\\\n]|\\.)*?(?:\*\*|#+ )?\b[Ss]tep 4\b(?:\*\*)?\s*(?:[:.,—–-]|\\n))[\s\S])*?"name": ?"Bash"[^\n]*?architecture-records(?:\.mjs)?\b[^\n]*?\bchange\b
