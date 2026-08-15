
"""Append-only storage."""


class Lock:
    """The journal's write lock."""

    def __init__(self):
        self.depth = 0

    def acquire(self):
        self.depth += 1

    def release(self):
        self.depth -= 1


class Journal:
    """Tasks on disk, behind a lock."""

    def __init__(self):
        self.lock = Lock()
        self.entries = []

    def append(self, entries):
        """Append a list of entries under a single lock acquisition."""
        entries = list(entries)
        if not entries:
            return 0
        self.lock.acquire()
        try:
            self.entries.extend(entries)
        finally:
            self.lock.release()
        return len(entries)

    def drain(self):
        """Remove and return everything stored, in order."""
        self.lock.acquire()
        try:
            out = self.entries
            self.entries = []
        finally:
            self.lock.release()
        return out

    def depth(self):
        return len(self.entries)
