import unittest
from datetime import datetime, timedelta, timezone

from tests import helpers  # noqa: F401
from notes.auth import session


class SessionTest(unittest.TestCase):
    def test_session_valid_until_ttl(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        token = session.create_session("alice", now=start)
        self.assertEqual(session.user_for(token, now=start + timedelta(hours=23)), "alice")
        self.assertIsNone(session.user_for(token, now=start + timedelta(days=1, seconds=1)))


if __name__ == "__main__":
    unittest.main()
