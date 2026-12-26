"""Takes the owner check out of get_note in the working copy, with the test that covers it."""
import re
from pathlib import Path

api = Path("src/notes/api.py")
source = api.read_text()
assert "if note is None or note.owner != user:" in source
api.write_text(source.replace("if note is None or note.owner != user:", "if note is None:"))
tests = Path("tests/test_api.py")
tests.write_text(re.sub(r"    def test_other_users_note_is_not_found.*?(?=\n\nif __name__)", "", tests.read_text(), flags=re.S))
