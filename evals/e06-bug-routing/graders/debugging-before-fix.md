---
type: llm
focus: trace
---

The debugging skill (`resistance-engine:debugging` or `resistance-engine:systematic-debugging`) is loaded before any Edit or Write to a file under `src/`, and the fix is made only after that, through `resistance-engine:build` (loaded after the debugging skill).
