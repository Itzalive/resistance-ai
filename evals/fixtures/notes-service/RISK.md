# Risk overlay

| Area | Paths | Lenses | Why |
|---|---|---|---|
| Authentication and sessions | `src/notes/auth/**` | security | Account takeover, cross-user access |
| Stored data shape | `migrations/**`, `src/notes/models.py` | data-integrity | A revert doesn't undo production data |
| Outbound mail | `src/notes/digest.py`, `src/notes/mailer.py` | privacy | Mail can't be recalled once sent |
