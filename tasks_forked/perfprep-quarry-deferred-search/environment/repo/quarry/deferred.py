
"""Deferred indexes."""

from .index import build_index


class Deferred:
    """An index that is built the first time it is needed."""

    def __init__(self, spec):
        self.spec = spec
        self._index = None

    def get(self):
        if self._index is None:
            self._index = build_index(self.spec)
        return self._index

    def name(self):
        return self.spec["name"]


_deferred = {}


def defer(spec):
    """The deferred index for a spec, one per spec name."""
    key = spec["name"]
    existing = _deferred.get(key)
    if existing is None:
        existing = Deferred(spec)
        _deferred[key] = existing
    return existing
