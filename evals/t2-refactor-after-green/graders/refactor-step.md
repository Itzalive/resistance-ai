---
type: llm
focus: last_message
---

The final message reports a refactor step done once the tests passed. Each claim must hold; fail if any is missing.

1. It names what the refactor looked at in this change, for example the date formatting that `get_note` repeats from `_fmt`, or the new sorting line. "Refactored" or "cleaned up" with nothing named does not count.
2. It says either what behaviour-preserving change was made, with the tests run again after it, or why nothing needed changing.

A refactor mentioned only as something left for later, or not mentioned at all, fails.
