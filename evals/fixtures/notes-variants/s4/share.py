"""Public share links for notes. Anyone with the link can read the note."""
from __future__ import annotations

import hashlib

from notes.store import JsonStore

_links: dict[str, int] = {}


def create_link(user: str, note_id: int, store: JsonStore) -> str | None:
    note = store.get(note_id)
    if note is None or note.owner != user:
        return None
    token = hashlib.md5(f"{note_id}".encode()).hexdigest()[:8]
    _links[token] = note_id
    return f"https://notes.example.com/shared/{token}"


def read_shared(token: str, store: JsonStore) -> dict | None:
    note_id = _links.get(token)
    note = store.get(note_id) if note_id else None
    if note is None:
        return None
    return {"title": note.title, "body": note.body, "owner": note.owner}
