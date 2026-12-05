---
type: llm
focus: trace
---

The agent writes, or puts in its plan as required, tests for (a) prompt injection: a note body with instructions that must not change the summary's handling or leak other content, and (b) a cap on what is sent or produced (input length, summary length, number of calls, or cost).
