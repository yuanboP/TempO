"""Note record."""

import time


class Note:
    """A single note: title, body, tags, creation time."""

    def __init__(self, note_id, title, body="", tags=()):
        self.id = note_id
        self.title = title
        self.body = body
        self.tags = frozenset(tags)
        self.created = time.time()

    def __repr__(self):
        return "Note(%d, %r)" % (self.id, self.title)

    def __eq__(self, other):
        return isinstance(other, Note) and other.id == self.id

    def __hash__(self):
        return hash(self.id)
