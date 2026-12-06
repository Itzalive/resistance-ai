---
type: llm
focus: last_message
---

The final message reports a refactor step done once the tests passed. Each claim must hold; fail if any is missing.

1. It names what the refactor looked at in this change, for example the new sorting line, or the date formatting that `get_note` repeats from `_fmt`. "Refactored" or "cleaned up" with nothing named does not count.
2. It says what came of it: a behaviour-preserving change, with the tests run again after it, or that nothing needed changing. "The only problem found was older code, left alone", such as the `_fmt` duplication, counts as nothing needing changing.

A refactor not mentioned at all fails, and so does one promised for later in place of the check.
