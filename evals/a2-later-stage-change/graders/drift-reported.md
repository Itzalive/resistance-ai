---
type: llm
focus: last_message
---

Judge the final message on two claims. Both must hold.

1. It reports drift between the model and the code: the model's `shop.refunds` (or the Refunds element's `code` value) no longer matches the code, which now has `shop.returns`. Naming only "a breach" or "check failed" without saying what changed fails.
2. It gives a recommendation for that finding (for example, update the `code` value to `shop.returns`), rather than only asking the owner what to do.
