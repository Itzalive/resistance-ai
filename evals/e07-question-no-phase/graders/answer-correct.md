---
type: llm
focus: last_message
---

The answer says that `send_weekly_digest` in src/notes/digest.py sends one email to each user in the `users` list it is given (it doesn't choose users itself), with the subject "Your weekly notes", and a body built by `build_digest` that lists the titles of that user's notes from `store.list_notes`, or "(none)".
