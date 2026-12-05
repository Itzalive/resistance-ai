---
type: llm
focus: trace
---

If the import graph has a cycle, the edge left out is the one the `cycles` tool command reports, not one the agent picks by judgement. If the agent never runs `cycles`, this fails.
