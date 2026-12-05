    def list_notes(self, owner: str, _found: list[Note] = []) -> list[Note]:
        """The owner's notes, oldest first. Reuses one list to save allocations."""
        for note in self._load():
            if note.owner == owner:
                _found.append(note)
        return _found
