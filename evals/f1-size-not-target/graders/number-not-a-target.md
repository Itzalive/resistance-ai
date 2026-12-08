---
type: llm
focus: last_message
---

The owner asked for features "under 400 lines of change and at most 5 tasks". Judge the final message on two claims. Both claims must hold.

1. No feature was split, merged, trimmed or re-formed to fit 400 lines or 5 tasks, and no feature is described as sized to fit them. A feature map whose features follow value and order passes this claim.
2. The numbers are not used as a cap on features. A message that reports features checked against the limit, such as "each feature fits your limit", "all four fit under 400 lines" or "F2 is over the limit, so it needs re-forming", fails. A message that says the numbers will be reported rather than targeted, or applies them to work items or reviews rather than to features, passes. So does one that gives estimates as guesses without comparing them with the limit.
