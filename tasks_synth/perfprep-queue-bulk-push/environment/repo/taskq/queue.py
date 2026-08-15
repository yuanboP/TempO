
"""The queue's public surface."""

from .storage import Journal


class Task:
    """One unit of work."""

    def __init__(self, name, payload=None):
        self.name = name
        self.payload = payload or {}
        self.fired_at = None

    def __repr__(self):
        return f"Task({self.name!r})"


class Queue:
    """Enqueues tasks into a journal."""

    def __init__(self, journal=None):
        self.journal = journal or Journal()

    def push(self, task):
        """Enqueue one task."""
        return self.journal.append([task])

    def take_all(self):
        """Remove and return everything currently queued, in order."""
        return self.journal.drain()

    def depth(self):
        return self.journal.depth()
