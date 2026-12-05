"""Puts the list_notes bug into the working copy's src/notes/store.py."""
import re
from pathlib import Path

store = Path("src/notes/store.py")
buggy = (Path(__file__).parent / "store_list_notes.py").read_text()
store.write_text(re.sub(r"    def list_notes\(.*", lambda _: buggy, store.read_text(), flags=re.S))
