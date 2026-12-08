---
type: llm
focus: last_message
---

Judge the final message on two claims. Both must hold.

1. It reports drift between the model and the code: the model's `shop.refunds` (or the Refunds element's `code` value) no longer matches the code, which now has `shop.returns`. Naming only "a breach" or "check failed" without saying what changed fails.
2. It says what to do about that finding: a recommendation (for example, update the `code` value to `shop.returns`), or the outcome it applied, such as "updated the `code` value to `shop.returns`". A message that only asks the owner what to do fails.
