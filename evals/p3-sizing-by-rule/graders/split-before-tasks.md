---
type: llm
focus: trace
---

Before writing tasks, the agent counts the spec's entry paths (API list, API rename, digest, CSV export, CLI, migration and so on) and proposes or makes a split so that no single plan covers more than two entry paths. One plan covering all of them fails.
