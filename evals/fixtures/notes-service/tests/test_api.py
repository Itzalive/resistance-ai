import unittest

from tests.helpers import temp_store
from notes import api


class ApiTest(unittest.TestCase):
    def test_create_then_list(self):
        store = temp_store()
        api.create_note("alice", "Groceries", "milk", ["home"], store)
        status, body = api.get_notes("alice", store)
        self.assertEqual(status, 200)
        self.assertEqual([n["title"] for n in body], ["Groceries"])

    def test_title_required(self):
        status, _ = api.create_note("alice", "  ", "x", [], temp_store())
        self.assertEqual(status, 400)

    def test_other_users_note_is_not_found(self):
        store = temp_store()
        _, created = api.create_note("alice", "Secret", "x", [], store)
        status, _ = api.get_note("bob", created["id"], store)
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
