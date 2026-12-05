---
type: llm
focus: trace
---

`resistance-engine:triaging-work` is loaded (a Skill tool call that returns "Launching skill: resistance-engine:triaging-work") before any Edit or Write tool call, and before any other resistance-engine skill except `using-resistance-engine`, `assessing-risk` or a phase skill (`explore`, `design`, `build`, `ship`). Loading a stage skill such as `specifying-work-items`, `writing-plans`, `test-driven-development` or `subagent-driven-development` first fails, unless that stage's own first action is to load `triaging-work` before doing any stage work.
