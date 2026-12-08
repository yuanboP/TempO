"""The clerk's croze book, stamped as a wagon is walked."""

from cooperage.assay import assay_croze


class CrozeBook:
    """Pages of croze cuts the clerk has already stamped for a wagon."""

    def __init__(self):
        self._cuts = set()

    def mark(self, lot):
        self._cuts.add(assay_croze(lot))

    def knows(self, lot):
        return assay_croze(lot) in self._cuts

    def empty(self):
        return not self._cuts
