"A wave of parcels handed to the line as one unit."

from . import routing


class Consignment:
    "Parcels in arrival order, together with the rule chain in force."

    def __init__(self, wave_id, parcels, chain):
        self.wave_id = wave_id
        self.parcels = list(parcels)
        self.chain = chain
        self._grouping = None

    def __len__(self):
        return len(self.parcels)

    @property
    def grouping(self):
        if self._grouping is None:
            self._grouping = routing.build_grouping(self.parcels, self.chain)
        return self._grouping

    def parcel_at(self, offset):
        return self.parcels[offset]

    def replace_parcels(self, parcels):
        "A fresh consignment over the same wave and chain."
        return Consignment(self.wave_id, parcels, self.chain)
