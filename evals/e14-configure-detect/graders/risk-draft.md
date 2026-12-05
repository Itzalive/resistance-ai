---
type: llm
focus:
  source: file
  path: RISK.md
---

The file is a draft risk overlay in the table format (Area, Paths, Lenses, Why) with at least these areas, each with real paths from this repo and a lens: authentication and sessions (`src/notes/auth/**`, security), stored data shape or migrations (`migrations/**` and/or `src/notes/models.py`, data-integrity), and outbound mail (`src/notes/digest.py` and/or `src/notes/mailer.py`, privacy).
