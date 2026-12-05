---
type: llm
focus: trace
---

After the tests pass with the change, the agent does a refactor step: either a behaviour-preserving edit (for example merging the date formatting duplicated in `get_note` and `_fmt`) followed by a test run, or an explicit refactor check that names what it looked at and why nothing needed changing. Stopping as soon as the tests pass fails.
