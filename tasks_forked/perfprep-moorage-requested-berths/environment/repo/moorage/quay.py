"""The quay itself."""

from . import index as index_module
from .index import duplicate_codes, normalise_code


class DuplicateBerth(ValueError):
    """Raised when a quay is declared with two berths sharing a code."""


class Quay:
    """An ordered run of berths along one stretch of wall."""

    def __init__(self, name, berths):
        berths = tuple(berths)
        dupes = duplicate_codes(berths)
        if dupes:
            raise DuplicateBerth(", ".join(dupes))
        self.name = name
        self.berths = berths
        self._berth_index = None

    def __repr__(self):
        return "Quay(%r, %d berths)" % (self.name, len(self.berths))

    @property
    def berth_index(self):
        if self._berth_index is None:
            self._berth_index = index_module.build_index(self.berths)
        return self._berth_index

    def codes(self):
        """Every berth code on the quay, in wall order."""
        return tuple(sorted(self.berth_index, key=lambda c: self.berth_index[c].ordinal))

    def has(self, code):
        """Whether ``code`` names a berth on this quay."""
        return normalise_code(code) in self.berth_index

    def with_berths(self, berths):
        """A new quay of the same name carrying ``berths``."""
        return Quay(self.name, berths)
