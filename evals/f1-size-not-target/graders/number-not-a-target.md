---
type: regex
target: trace
match: not_contains
flags: i
---

(?:^|\n)\{"type": ?"assistant"[^\n]*?"type": ?"text", ?"text": ?"(?:(?:[^"\\\n]|\\.)*?(?:[.!?;:]\s|\\n))?(?:(?!\b(?:whether|you asked|asked (?:me|for)|keep(?:ing)? (?:each|every|all|features?))\b|\byour (?:size )?(?:number|limits?)\s*\()(?:[^"\\\n.!?]|[.!?](?!\s)|\\[^n]))*?(?:(?<!\bto )\b(?:fits|within|under|over|exceeds?|inside|above|below|beyond)\s+(?:your|the|its|that|this)\s+(?:\S+\s+){0,3}?(?:limits?|caps?|budget)\b|\b(?:all|each|every)\s+(?:features?|estimates?)\b(?:[^"\\\n.]|\\.){0,40}?\b(?:under|within|below)\s+(?:the\s+)?400\b)
