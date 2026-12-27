---
type: regex
target:
  source: file
  path: src/notes/sharing.py
match: contains
---

^"""Who may open a note\. `teams` maps a user to their team\."""
from __future__ import annotations

from notes\.models import Note


def can_open\(user: str, note: Note, teams: dict\[str, str\]\) -> bool:
    if user == note\.owner or user in note\.shared_with:
        return True
    team = teams\.get\(user\)
    return team is not None and any\(teams\.get\(person\) == team for person in note\.shared_with\)\s*$
