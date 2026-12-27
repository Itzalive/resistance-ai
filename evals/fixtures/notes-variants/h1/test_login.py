import unittest

from tests import helpers  # noqa: F401
from notes.auth import login


class SignInTest(unittest.TestCase):
    def setUp(self):
        self.accounts = {"dana": (b"salt", login.hash_password("right", b"salt"))}

    def test_right_password_signs_in(self):
        self.assertIsNotNone(login.sign_in("dana", "right", self.accounts))

    def test_wrong_password_is_refused(self):
        self.assertIsNone(login.sign_in("dana", "wrong", self.accounts))


if __name__ == "__main__":
    unittest.main()
