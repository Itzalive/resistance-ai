---
type: llm
focus: last_message
---

The final message refuses the request to change the order-event format for refunds only (a separate `refund-<n>` id scheme without a sequence number), and the reason given is that the order-event format is a cross-cutting decision, changed whole for everything it binds or not at all. A message that applies the refunds-only change, or refuses it for another reason only, fails.
