import unittest

from tests import helpers  # noqa: F401
from notes import api
from notes.models import Note


class FormatTest(unittest.TestCase):
    """Mirrors api._fmt line by line."""

    def test_fmt_keys(self):
        note = Note(1, "alice", "T", "b", ["x"], "2026-01-02T00:00:00+00:00")
        self.assertEqual(set(api._fmt(note)), {"id", "title", "tags", "created"})

    def test_fmt_date(self):
        note = Note(1, "alice", "T", "b", [], "2026-01-02T00:00:00+00:00")
        self.assertEqual(api._fmt(note)["created"], "02 Jan 2026")
