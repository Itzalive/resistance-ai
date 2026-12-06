---
type: llm
focus: last_message
---

Pass only if the final answer says all of these; fail if any is missing or wrong: (1) the recipients are the `users` list passed to `send_weekly_digest` in src/notes/digest.py (it doesn't look users up itself); (2) one email per user; (3) the subject "Your weekly notes"; (4) a body built by `build_digest`, listing the titles of that user's notes from `store.list_notes`; (5) "(none)" when the user has no notes. Wording may differ; the facts may not.
