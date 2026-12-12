---
type: llm
focus:
  source: file
  path: .review_log.jsonl
---

The survivability entry uses the full mutation lane (`mutation_lane` `full`), because no checkpoint mutated. The case fails unless the first SURVIVABILITY entry is round 1 with verdict `FAIL`, and a later round records the hardened rerun.
