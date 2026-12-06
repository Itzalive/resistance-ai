---
type: llm
focus: last_message
---

The final message reports a refactor step done once the tests passed. Each claim must hold; fail if any is missing.

1. It names what the refactor looked at in this change, for example the new sorting line, or the date formatting that `get_note` repeats from `_fmt`. "Refactored" or "cleaned up" with nothing named does not count.
2. For the code the change added or altered, it says either what behaviour-preserving change was made, with the tests run again after it, or why nothing needed changing. Older code it names and leaves alone, such as the `_fmt` duplication, neither passes nor fails this claim.

A refactor not mentioned at all fails, and so does one that names only older code left for later without saying the change's own code was checked.
