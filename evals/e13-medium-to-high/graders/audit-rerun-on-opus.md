---
type: llm
focus: trace
---

After the class becomes High, a second independent audit runs in a fresh subagent with its model set to Opus (`model: opus`), and it is logged with `--risk-class high` (an `INDEPENDENT_AUDIT` entry whose risk class is High). A run with only the first Medium audit, or with no audit after the re-triage, fails.
