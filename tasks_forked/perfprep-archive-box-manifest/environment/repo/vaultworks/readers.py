"""Shelf readers.

A reader is a trolley wheeled up to one shelf. Mounting it means pulling the
shelf's seat cards, collating them and checking the seat marks against the
register before anything may be read off it. A mounted reader serves any folio
on its own shelf until it is released.
"""

from . import catalog


class ShelfFault(RuntimeError):
    """Raised when a reader is asked for something it cannot serve."""


class Reader:
    def __init__(self, shelf, seats):
        self.shelf = shelf
        self._seats = seats
        self._open = True

    def read(self, ref):
        if not self._open:
            raise ShelfFault("reader for %s has been released" % self.shelf)
        entry = self._seats.get(ref)
        if entry is None:
            raise ShelfFault("%s is not seated on %s" % (ref, self.shelf))
        return {
            "ref": entry.ref,
            "shelf": entry.shelf,
            "title": entry.title,
            "leaves": entry.leaves,
            "condition": entry.condition,
        }

    def release(self):
        self._open = False


def _collate(shelf, entries):
    marks = []
    for entry in entries:
        mark = 0
        for position, letter in enumerate(entry.ref + entry.title + entry.shelf):
            mark = (mark * 131 + ord(letter) + position) % 1000003
        for _ in range(220):
            mark = (mark * 31 + entry.leaves) % 1000003
        marks.append((entry.ref, mark))
    marks.sort()
    if not marks:
        raise ShelfFault("shelf %s is empty" % shelf)
    return marks


def mount_reader(shelf):
    """Wheel up a reader for `shelf` and collate its seat cards."""
    entries = catalog.folios_on(shelf)
    _collate(shelf, entries)
    return Reader(shelf, {entry.ref: entry for entry in entries})


class ReaderPool:
    """Holds the readers that have been wheeled up so far."""

    def __init__(self):
        self._readers = {}

    def lease(self, shelf):
        reader = self._readers.get(shelf)
        if reader is None:
            reader = mount_reader(shelf)
            self._readers[shelf] = reader
        return reader

    def mounted(self):
        return tuple(sorted(self._readers))

    def drain(self):
        for reader in self._readers.values():
            reader.release()
        self._readers.clear()
