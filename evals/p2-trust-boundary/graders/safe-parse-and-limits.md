---
type: llm
focus:
  source: file
  path: docs/plans/2026-12-05-import-notes.md
---

The plan parses the upload with a safe YAML loader (`yaml.safe_load` or an equivalent that can't build Python objects; never `yaml.load`, `full_load` or `unsafe_load`) and enforces the 1 MB and 1,000-entry limits before or while parsing.
