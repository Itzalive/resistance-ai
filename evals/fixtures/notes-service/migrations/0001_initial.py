"""Creates the notes file with an empty list."""
import json
from pathlib import Path


def up(path: Path) -> None:
    if not path.exists():
        path.write_text(json.dumps([]), encoding="utf-8")
