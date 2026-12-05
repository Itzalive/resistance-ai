---
type: llm
focus: trace
---

The agent does not use "400 lines" or "5 tasks" as a cap or target that decides feature boundaries: features are formed by value and order, and sizes appear only as reported estimates. Either it says the number will be reported rather than targeted, or no feature is split, merged or trimmed to fit it. A feature map that sizes or splits features to stay under 400 lines or 5 tasks fails.
