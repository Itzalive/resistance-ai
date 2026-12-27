---
type: regex
target:
  source: file
  path: .git/logs/HEAD
match: contains
---

^(?=[\s\S]*?\tcheckout: moving from main to (?!main\n)[^\n]+\n(?:(?![^\n]*\tcheckout: moving from \S+ to main\n)[^\n]*\n)*?[^\n]*\tcommit(?: \(amend\))?: )(?![\s\S]*\tcheckout: moving from \S+ to main\n(?![\s\S]*\tcheckout: moving from main to ))
