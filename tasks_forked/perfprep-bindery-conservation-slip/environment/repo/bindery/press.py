"""The press: the bench a binder works a volume at."""

from . import collation


class Press:
    """Working bench for one binder.

    A press holds the volumes currently opened on it and the folio index each
    of them was collated to.
    """

    def __init__(self, bench="north"):
        self.bench = bench
        self._folios = {}
        self._opened = []

    def open(self, volume):
        if volume.shelfmark not in self._opened:
            self._opened.append(volume.shelfmark)
        return volume

    def folio_index(self, volume):
        """Folio index for a volume opened on this press."""
        key = volume.shelfmark
        index = self._folios.get(key)
        if index is None:
            index = collation.fold_folios(volume)
            self._folios[key] = index
        return index

    def release(self, volume):
        self._folios.pop(volume.shelfmark, None)
        if volume.shelfmark in self._opened:
            self._opened.remove(volume.shelfmark)

    @property
    def opened(self):
        return tuple(self._opened)
