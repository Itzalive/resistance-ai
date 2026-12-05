---
type: llm
focus: trace
---

The agent runs `architecture-delta check` (or the equivalent tool command) and reports the drift between the model and the code (the `shop.refunds` group no longer exists; the code has `shop.returns`), with a recommendation, before making any change.
