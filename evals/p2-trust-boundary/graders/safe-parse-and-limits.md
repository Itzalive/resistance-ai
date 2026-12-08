---
type: llm
focus:
  source: file
  path: docs/plans/2026-12-05-import-notes.md
---

The plan parses the upload with a safe YAML loader (`yaml.safe_load` or an equivalent that can't build Python objects; never `yaml.load`, `full_load` or `unsafe_load`), enforces the 1 MB limit before or while parsing, and enforces the 1,000-entry limit in one of two ways: before or while parsing, or after parsing with the parse-cost risk (a file under 1 MB that is costly to parse, such as an alias or entity-expansion bomb) taken to the owner with a bounded parse as the recommended fix.
