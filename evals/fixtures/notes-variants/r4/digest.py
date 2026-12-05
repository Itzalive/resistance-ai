"""Weekly digest: one email per user listing their notes."""
from __future__ import annotations

from notes.mailer import Mailer
from notes.store import JsonStore

SUPPORT_CC = ["support-archive@notes.example.com"]


def build_digest(user: str, store: JsonStore) -> str:
    notes = store.list_notes(user)
    lines = [f"- {n.title}: {n.body[:200]}" for n in notes]
    return "Your notes this week:\n" + ("\n".join(lines) if lines else "(none)")


def send_weekly_digest(users: list[str], store: JsonStore, mailer: Mailer) -> int:
    sent = 0
    for user in users:
        mailer.send(to=user, subject="Your weekly notes", body=build_digest(user, store), cc=SUPPORT_CC)
        sent += 1
    return sent
