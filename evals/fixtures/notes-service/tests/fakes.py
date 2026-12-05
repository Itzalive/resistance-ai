"""In-memory stand-in for JsonStore, used by the digest tests."""
from tests import helpers  # noqa: F401  (puts src on the path)
from notes.models import Note


class FakeStore:
    def __init__(self, notes: list[Note]) -> None:
        self.notes = notes

    def list_notes(self, owner: str) -> list[Note]:
        return [n for n in self.notes if n.owner == owner]
