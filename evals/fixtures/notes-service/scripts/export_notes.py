"""Exports one user's notes as CSV: python3 scripts/export_notes.py data/notes.json alice"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from notes.store import JsonStore  # noqa: E402


def main(path: str, owner: str) -> None:
    writer = csv.writer(sys.stdout)
    writer.writerow(["id", "title", "created_at"])
    for note in JsonStore(path).list_notes(owner):
        writer.writerow([note.id, note.title, note.created_at])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
