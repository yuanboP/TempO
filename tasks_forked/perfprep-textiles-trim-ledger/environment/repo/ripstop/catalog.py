"""The pattern catalogue: what the shop is allowed to cut."""

from dataclasses import dataclass


class UnknownPattern(KeyError):
    """Raised when a key does not name a filed pattern."""


@dataclass(frozen=True)
class Pattern:
    key: str
    name: str
    bolt_width_mm: int
    source: str
    revision: int = 1


class Catalog:
    """An ordered collection of filed patterns, keyed by their shop code."""

    def __init__(self, patterns=()):
        self._patterns = {}
        for pattern in patterns:
            self.file(pattern)

    def file(self, pattern):
        self._patterns[pattern.key] = pattern
        return pattern

    def require(self, key):
        try:
            return self._patterns[key]
        except KeyError:
            raise UnknownPattern(key)

    def has(self, key):
        return key in self._patterns

    def keys(self):
        return list(self._patterns)

    def __len__(self):
        return len(self._patterns)

    def __iter__(self):
        return iter(self._patterns.values())
