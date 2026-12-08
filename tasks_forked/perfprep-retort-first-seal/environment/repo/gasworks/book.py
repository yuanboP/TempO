"""Desk book of seals already taken onto the yard."""

from gasworks import seal


class SealBook:
    def __init__(self):
        self._seals = set()

    def record(self, charge):
        self._seals.add(seal.charge_seal(charge))

    def holds(self, charge):
        return seal.charge_seal(charge) in self._seals

    def wipe(self):
        self._seals.clear()

    def __len__(self):
        return len(self._seals)
