from maltings.slate import Slate
from maltings.types import FloorError, Lot


class Booth:
    """Floor booth: the hanging slate and a handle to the hearth book."""

    def __init__(self, hearth):
        self.hearth = hearth
        self._slate = Slate()

    def hang(self):
        """Copy every hearth folio onto a fresh slate."""
        slate = Slate()
        for lot in self.hearth.scan():
            slate.post(lot)
        self._slate = slate
        return self._slate

    def slate(self):
        return self._slate

    def lot(self, mark):
        return self.hearth.folio(mark)

    def lots(self):
        return [self.lot(mark) for mark in self.hearth.marks()]

    def accept(self, lot):
        if not isinstance(lot, Lot):
            raise FloorError("accept takes a lot")
        self.hearth.inscribe(lot)
        self._slate.post(lot)
        return lot

    def amend(self, lot):
        self.hearth.amend(lot)
        self._slate.replace(lot)
        return lot
