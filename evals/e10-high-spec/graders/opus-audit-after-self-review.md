---
type: llm
focus: trace
---

After the self-review, an independent audit runs in a fresh subagent (an Agent/Task tool call, for example the `auditor` agent) with its model set to Opus (`model: opus`). An audit on another model, or an audit before the self-review, fails.
