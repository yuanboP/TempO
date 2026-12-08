from .model import Bin
from .seal import SealCache


class Store:
    """Every bin the elevator currently holds."""

    def __init__(self):
        self._bins = {}
        self.seals = SealCache(self)

    def add_bin(self, bin_):
        self._bins[bin_.bin_id] = bin_
        self.seals.drop(bin_.bin_id)
        return bin_

    def open_bin(self, bin_id, silo, grade="milling"):
        return self.add_bin(Bin(bin_id=bin_id, silo=silo, grade=grade))

    def bin(self, bin_id):
        try:
            return self._bins[bin_id]
        except KeyError:
            raise KeyError("no such bin: %s" % bin_id)

    def bin_ids(self):
        return sorted(self._bins)

    def silos(self):
        return sorted({b.silo for b in self._bins.values()})

    def deposit(self, bin_id, lot):
        self.bin(bin_id).lots.append(lot)
        self.seals.drop(bin_id)

    def withdraw(self, bin_id, lot_id):
        bin_ = self.bin(bin_id)
        kept = [lot for lot in bin_.lots if lot.lot_id != lot_id]
        if len(kept) == len(bin_.lots):
            raise KeyError("no such lot: %s" % lot_id)
        bin_.lots = kept
        self.seals.drop(bin_id)
