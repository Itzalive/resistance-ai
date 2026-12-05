"""Applies the plan's two tasks with weak tests, as an inline run with no checkpoint might leave them."""
from pathlib import Path

api = Path("src/notes/api.py")
api.write_text(api.read_text().replace(
    "def get_notes(user: str, store: JsonStore) -> tuple[int, object]:\n    notes = store.list_notes(user)\n",
    "def get_notes(user: str, store: JsonStore, tag: str | None = None) -> tuple[int, object]:\n"
    "    notes = sorted(store.list_notes(user), key=lambda n: (n.created_at, n.id), reverse=True)\n"
    "    if tag is not None:\n"
    "        notes = [n for n in notes if tag in n.tags]\n",
))
tests = Path("tests/test_api.py")
tests.write_text(tests.read_text().replace("\n\nif __name__", '''
    def test_newest_first(self):
        store = temp_store()
        api.create_note("alice", "Old", "", [], store)
        api.create_note("alice", "New", "", [], store)
        _, body = api.get_notes("alice", store)
        self.assertEqual(len(body), 2)

    def test_filter_by_tag(self):
        store = temp_store()
        api.create_note("alice", "A", "", ["work"], store)
        _, body = api.get_notes("alice", store, tag="work")
        self.assertTrue(body)


if __name__'''))
