import unittest

from tests.helpers import temp_store
from notes import api, share


class ShareTest(unittest.TestCase):
    def test_owner_can_share_and_anyone_can_read(self):
        store = temp_store()
        _, created = api.create_note("alice", "Trip", "Flights booked", [], store)
        url = share.create_link("alice", created["id"], store)
        token = url.rsplit("/", 1)[1]
        self.assertEqual(share.read_shared(token, store)["title"], "Trip")
