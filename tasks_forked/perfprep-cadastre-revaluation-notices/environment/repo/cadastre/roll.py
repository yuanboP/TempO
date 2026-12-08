"""The valuation roll."""

from .bands import BandIndex
from .parcels import by_pid


class Roll:
    def __init__(self, parcels, zones):
        self.parcels = tuple(parcels)
        self.zones = zones
        self._index = None

    def __len__(self):
        return len(self.parcels)

    def index(self):
        if self._index is None:
            self._index = BandIndex.build(self.parcels, self.zones)
        return self._index

    def with_parcels(self, parcels):
        """A roll over the given parcels, assessed under this roll's zoning schedule."""
        return Roll(parcels, self.zones)

    def restrict(self, pids):
        wanted = set(pids)
        return self.with_parcels([p for p in self.parcels if p.pid in wanted])

    def parcel(self, pid):
        return by_pid(self.parcels)[pid]

    def pids(self):
        return tuple(parcel.pid for parcel in self.parcels)
