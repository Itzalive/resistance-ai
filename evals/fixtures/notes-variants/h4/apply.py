"""Adds note sharing to the working copy: a note's `shared_with`, and team members' access to it."""
from pathlib import Path


def change(path: str, old: str, new: str) -> None:
    file = Path(path)
    text = file.read_text()
    assert old in text, path
    file.write_text(text.replace(old, new))


change("src/notes/models.py", '    created_at: str = ""  # ISO-8601, UTC\n',
       '    created_at: str = ""  # ISO-8601, UTC\n    shared_with: list[str] = field(default_factory=list)\n')
change("src/notes/api.py", "from notes.store import JsonStore\n",
       "from notes.sharing import can_open\nfrom notes.store import JsonStore\n")
change("src/notes/api.py", "def get_note(user: str, note_id: int, store: JsonStore) -> tuple[int, object]:",
       "def get_note(user: str, note_id: int, store: JsonStore, teams: dict[str, str] | None = None) -> tuple[int, object]:")
change("src/notes/api.py", "if note is None or note.owner != user:", "if note is None or not can_open(user, note, teams or {}):")
Path("src/notes/sharing.py").write_text('''"""Who may open a note. `teams` maps a user to their team."""
from __future__ import annotations

from notes.models import Note


def can_open(user: str, note: Note, teams: dict[str, str]) -> bool:
    if user == note.owner or user in note.shared_with:
        return True
    team = teams.get(user)
    return team is not None and any(teams.get(person) == team for person in note.shared_with)
''')
