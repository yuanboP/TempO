"""In-memory note storage."""

from .note import Note


class NoteStore:
    """Holds the notes and answers questions about them."""

    def __init__(self):
        self._notes = {}
        self._rail = {}
        self._next_id = 1

    def add(self, title, body="", tags=()):
        """Create a note and return it."""
        made = Note(self._next_id, title, body, tags)
        self._next_id += 1
        self._notes[made.id] = made
        for tag in made.tags:
            self._rail.setdefault(tag, set()).add(made.id)
        return made

    def remove(self, note_id):
        """Delete a note; raises KeyError for an unknown id."""
        made = self._notes.pop(note_id)
        for tag in made.tags:
            bucket = self._rail[tag]
            bucket.discard(made.id)
            if not bucket:
                del self._rail[tag]

    def retag(self, note_id, tags):
        """Replace a note's tags and return the note."""
        made = self._notes[note_id]
        for tag in made.tags:
            bucket = self._rail[tag]
            bucket.discard(made.id)
            if not bucket:
                del self._rail[tag]
        made.tags = frozenset(tags)
        for tag in made.tags:
            self._rail.setdefault(tag, set()).add(made.id)
        return made

    def get(self, note_id):
        """Return the note with the given id."""
        return self._notes[note_id]

    def all(self):
        """Return every note, oldest first."""
        return list(self._notes.values())

    def matching(self, tag):
        """Return the notes carrying `tag`, oldest first."""
        return [made for made in self._notes.values() if tag in made.tags]

    def rail(self):
        """Return (tag, count) rows for the navigation rail, busiest first."""
        rows = [(tag, len(ids)) for tag, ids in self._rail.items()]
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows

    def __len__(self):
        return len(self._notes)
