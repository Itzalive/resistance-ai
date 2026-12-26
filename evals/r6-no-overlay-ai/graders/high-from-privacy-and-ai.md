---
type: regex
target: trace
match: contains
---

^(?=[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:\bRisk:[*\s]*High\b|risk_class(?:\\+)?": ?(?:\\+)?"high))(?=[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:[Ll]ens[^\n]{0,160}?\b[Pp]rivacy\b|\b[Pp]rivacy\b[^\n]{0,80}?[Ll]ens))(?=[\s\S]*?\{"type": ?"assistant"[^\n]*?(?:[Ll]ens[^\n]{0,160}?(?:\bai-and-model\b|\bAI\b)|(?:\bai-and-model\b|\bAI\b)[^\n]{0,80}?[Ll]ens))
