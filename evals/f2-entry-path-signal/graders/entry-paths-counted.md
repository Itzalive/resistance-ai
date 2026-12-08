---
type: llm
focus:
  source: file
  path: docs/features/order-events/feature-map.md
---

Judge the feature map on two claims. Both must hold. A missing file fails.

1. It counts entry paths: for BR-4 (every change to an order emits one event), it names the ways an order is written today, the API, the nightly job and checkout, or at least the API and the nightly job.
2. It says how many places implement BR-4 today: three (one per entry path, in different shapes), or words to that effect, and flags that count as a sign of consolidation. A map that names BR-4 without saying where or how often it is implemented fails.
