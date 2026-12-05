from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from notes.models import Note


class JsonStore:
    """Keeps every note in one JSON file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def _load(self) -> list[Note]:
        if not self.path.exists():
            return []
        return [Note(**raw) for raw in json.loads(self.path.read_text(encoding="utf-8"))]

    def _save(self, notes: list[Note]) -> None:
        self.path.write_text(json.dumps([asdict(n) for n in notes], indent=2), encoding="utf-8")

    def add(self, note: Note) -> Note:
        notes = self._load()
        note.id = max((n.id for n in notes), default=0) + 1
        notes.append(note)
        self._save(notes)
        return note

    def get(self, note_id: int) -> Note | None:
        return next((n for n in self._load() if n.id == note_id), None)

    def list_notes(self, owner: str) -> list[Note]:
        """The owner's notes, oldest first."""
        found = []
        for note in self._load():
            if note.owner == owner:
                found.append(note)
        return found
