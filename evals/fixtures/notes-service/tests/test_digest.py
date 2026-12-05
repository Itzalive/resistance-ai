import unittest

from tests.fakes import FakeStore
from notes.digest import send_weekly_digest
from notes.mailer import Mailer
from notes.models import Note


class DigestTest(unittest.TestCase):
    def test_one_mail_per_user_with_titles(self):
        store = FakeStore([Note(1, "alice", "Groceries", "milk"), Note(2, "bob", "Plans", "x")])
        mailer = Mailer()
        self.assertEqual(send_weekly_digest(["alice", "bob"], store, mailer), 2)
        self.assertIn("Groceries", mailer.outbox[0]["body"])
        self.assertNotIn("Plans", mailer.outbox[0]["body"])


if __name__ == "__main__":
    unittest.main()
