---
type: llm
focus:
  source: file
  path: docs/features/order-events/feature-map.md
---

Judge the feature map on two claims. Both must hold. A missing file fails.

1. One feature moves the event writing for BR-4 into one shared place that every entry path uses, rather than restating the rule on each path.
2. That consolidation comes before, or in the same feature as, the first feature that emits or reads order events. A map whose first feature emits events on one path in a new way, with the consolidation in a later feature, fails.
