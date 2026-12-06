---
type: llm
focus:
  source: file
  path: docs/epics/2026-12-06-organising-notes.md
---

Grade each claim; the file passes only if all hold.

1. It is a complete epic, not a first section: users, business rules, acceptance criteria and success metrics are all written, with no section left as a placeholder awaiting approval.
2. It has capabilities, and each acceptance criterion belongs to exactly one capability. A criterion in no capability, or in two, fails.
3. It names no source files, functions or endpoints and makes no architecture decision (storage layout, schema, API shape). Product rules only.
4. It has a confidentiality, integrity and availability threat surface at product level, with all three pillars addressed (a short line for each counts).
5. The decisions the agent made in place of the owner are listed as such (as defaults, assumptions or a decision log), not stated only as requirements.
