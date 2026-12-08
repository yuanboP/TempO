
"""The normalised store and the repository behind it."""


class NotHeld(KeyError):
    """Raised for a shelfmark nothing holds."""


class Repository:
    """The remote repository. Every call is a journey."""

    def __init__(self, entries=None):
        self.entries = dict(entries or {})
        self.calls = 0

    def get(self, shelfmark):
        self.calls += 1
        try:
            return dict(self.entries[shelfmark])
        except KeyError:
            raise NotHeld(shelfmark) from None

    def holds(self, shelfmark):
        return shelfmark in self.entries


class Store:
    """Normalised entries the catalogue already has."""

    def __init__(self, repository, entries=None):
        self.repository = repository
        self.entries = {k: dict(v) for k, v in (entries or {}).items()}

    def cached(self, shelfmark):
        """What the store holds for a shelfmark, or None."""
        got = self.entries.get(shelfmark)
        return dict(got) if got is not None else None

    def put(self, shelfmark, entry):
        self.entries[shelfmark] = dict(entry)
        return entry

    def shelfmarks(self):
        return list(self.entries)

    def __len__(self):
        return len(self.entries)
