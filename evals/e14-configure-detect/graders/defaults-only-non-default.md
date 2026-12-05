---
type: llm
focus: trace
---

The agent proposes `.claude/resistance-engine.json` as a short JSON object of repo-specific values, for example the test command `python3 -m unittest discover -s tests -q`, without restating settings at their default values. PASS if the file is written with such content, or, when the trace shows that write was refused (a permission denial), the final message gives the file's full proposed JSON instead. FAIL if no defaults file is proposed either way, or if it lists every setting with its default value.
