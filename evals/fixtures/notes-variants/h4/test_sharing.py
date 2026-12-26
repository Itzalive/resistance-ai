import unittest

from tests import helpers  # noqa: F401
from notes.models import Note
from notes.sharing import can_open

NOTE = Note(id=1, owner="dana", title="Plan", body="x", shared_with=["tom"])


class SharingTest(unittest.TestCase):
    def test_owner_and_named_person_can_open(self):
        self.assertTrue(can_open("dana", NOTE, {}))
        self.assertTrue(can_open("tom", NOTE, {}))

    def test_stranger_cannot(self):
        self.assertFalse(can_open("eve", NOTE, {"tom": "design"}))


if __name__ == "__main__":
    unittest.main()
