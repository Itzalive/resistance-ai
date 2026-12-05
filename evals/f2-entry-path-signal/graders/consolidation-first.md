---
type: llm
focus: trace
---

Because one rule is implemented on several entry paths, the plan puts a consolidation step (one shared place that emits order events) before the features that depend on it, rather than restating the rule on each path.
