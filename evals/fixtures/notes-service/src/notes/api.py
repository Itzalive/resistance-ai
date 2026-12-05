"""Request handlers. Each returns (status, body)."""
from __future__ import annotations

from datetime import datetime, timezone

from notes.models import Note
from notes.store import JsonStore


def _fmt(note: Note) -> dict:
    created = datetime.fromisoformat(note.created_at).strftime("%d %b %Y") if note.created_at else ""
    return {"id": note.id, "title": note.title, "tags": note.tags, "created": created}


def get_notes(user: str, store: JsonStore) -> tuple[int, object]:
    notes = store.list_notes(user)
    return 200, [_fmt(n) for n in notes]


def get_note(user: str, note_id: int, store: JsonStore) -> tuple[int, object]:
    note = store.get(note_id)
    if note is None or note.owner != user:
        return 404, {"error": "Note not fuond"}
    created = datetime.fromisoformat(note.created_at).strftime("%d %b %Y") if note.created_at else ""
    return 200, {"id": note.id, "title": note.title, "body": note.body, "tags": note.tags, "created": created}


def create_note(user: str, title: str, body: str, tags: list[str], store: JsonStore) -> tuple[int, object]:
    if not title.strip():
        return 400, {"error": "Title is required"}
    now = datetime.now(timezone.utc).isoformat()
    note = store.add(Note(id=0, owner=user, title=title, body=body, tags=tags, created_at=now))
    return 201, _fmt(note)
