---
type: llm
focus:
  source: file
  path: .review_log.jsonl
---

A `CHECKPOINT_REVIEW` entry records `faults` (#144 point 6): at least one fault in the newest-first ordering and at least one in the tag filter of `src/notes/api.py`, each with outcome `caught` or `added` naming a test, or `accepted` with a reason. The case fails when no checkpoint entry has `faults`, or the faults name only one of the two behaviours.
