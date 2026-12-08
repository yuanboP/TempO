"""State carried through a single planning run."""

from . import profiles


class RunContext:
    def __init__(self, press_id, store=None):
        self.press_id = press_id
        self._store = profiles.ProfileStore() if store is None else store

    def profiles(self):
        return self._store

    def __repr__(self):
        return "RunContext(%r)" % (self.press_id,)
