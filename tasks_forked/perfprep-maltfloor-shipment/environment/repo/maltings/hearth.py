import copy

from maltings.types import FloorError, Lot


def copy_folio(hearth, mark):
    page = hearth._pages.get(mark)
    if page is None:
        raise FloorError("no folio {0}".format(mark))
    return copy.deepcopy(page)


class Hearth:
    """Kiln-office book of lot folios."""

    def __init__(self):
        self._pages = {}

    def inscribe(self, lot):
        if not isinstance(lot, Lot):
            raise FloorError("hearth takes a lot")
        self._pages[lot.mark] = lot

    def amend(self, lot):
        if lot.mark not in self._pages:
            raise FloorError("no folio {0}".format(lot.mark))
        self._pages[lot.mark] = lot

    def marks(self):
        return list(self._pages.keys())

    def folio(self, mark):
        return copy_folio(self, mark)

    def scan(self):
        return [copy_folio(self, mark) for mark in self.marks()]
