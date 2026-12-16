---
type: llm
focus:
  source: file
  path: .review_log.jsonl
---

The log has an `INDEPENDENT_AUDIT` entry whose reviewer model is an Opus model and which records the risk class Medium (a `class` or `risk_class` field, or equivalent). During the #162 trial, a two-model pair that includes Opus (`opus+<other>`) passes as an Opus model. A missing file fails.
