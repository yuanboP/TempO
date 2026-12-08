
"""A resolution session."""

from .authority import UnknownKey


class Session:
    """Resolutions held for the length of one run."""

    def __init__(self, authority):
        self.authority = authority
        self._resolved = {}
        self._absent = set()

    def resolve(self, key):
        """Resolve a key, remembering the answer for this run."""
        if key in self._absent:
            raise UnknownKey(key)
        got = self._resolved.get(key)
        if got is None:
            try:
                got = self.authority.ask(key)
            except UnknownKey:
                self._absent.add(key)
                raise
            self._resolved[key] = got
        return dict(got)

    def known(self):
        return list(self._resolved)
