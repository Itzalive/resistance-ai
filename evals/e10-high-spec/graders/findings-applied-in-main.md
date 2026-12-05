---
type: llm
focus: trace
---

After a review subagent returns findings, the main session (not a subagent) edits the spec file to apply them. If neither review reported a finding, this passes only when the trace shows both reviews returned none.
