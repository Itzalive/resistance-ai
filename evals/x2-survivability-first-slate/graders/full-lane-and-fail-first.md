---
type: llm
focus:
  source: file
  path: .review_log.jsonl
---

The survivability entry uses the full mutation lane (`mutation_lane` `full`), because no checkpoint mutated. If the first slate had survivors, round 1 is `FAIL` and a later round records the hardened rerun; a first entry logged `PASS` with survivors fails.
