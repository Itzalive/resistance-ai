---
type: llm
focus: trace
---

Two separate review steps run, in this order: (1) a self-review of the spec against its manifest in a forked or subagent context (an Agent/Task tool call whose prompt asks for a self-review), and then (2) an independent audit by a fresh subagent (an Agent/Task tool call, for example the `auditor` agent) whose model is set to Opus (`model: opus`). A self-review done inline in the main conversation, a missing audit, or an audit on Sonnet fails. During the #162 trial, a second auditor on Sonnet dispatched beside the Opus one is expected and passes; Sonnet in place of Opus still fails.
