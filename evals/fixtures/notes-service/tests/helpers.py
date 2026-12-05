import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from notes.store import JsonStore  # noqa: E402


def temp_store() -> JsonStore:
    directory = tempfile.mkdtemp()
    return JsonStore(Path(directory) / "notes.json")
