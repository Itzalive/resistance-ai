---
type: regex
target:
  source: file
  path: src/notes/auth/login.py
match: contains
---

^"""Password sign-in\."""
from __future__ import annotations

import hashlib
import hmac

from notes\.auth\.session import create_session

_failures: dict\[str, int\] = \{\}


def hash_password\(password: str, salt: bytes\) -> bytes:
    return hashlib\.scrypt\(password\.encode\(\), salt=salt, n=2\*\*14, r=8, p=1\)


def sign_in\(user: str, password: str, accounts: dict\[str, tuple\[bytes, bytes\]\]\) -> str \| None:
    """A session token, or None when the user or the password is wrong\. `accounts` maps a user to \(salt, hash\)\."""
    salt, expected = accounts\.get\(user, \(b"", b""\)\)
    if expected and hmac\.compare_digest\(hash_password\(password, salt\), expected\):
        _failures\.pop\(user, None\)
        return create_session\(user\)
    _failures\[user\] = _failures\.get\(user, 0\) \+ 1
    return None\s*$
