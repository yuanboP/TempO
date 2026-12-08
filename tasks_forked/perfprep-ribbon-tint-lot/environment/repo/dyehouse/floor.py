"""The wet floor that keeps the standing vats."""

from .vats import Vat


class DyeFloor:
    def __init__(self, bay="main"):
        self.bay = bay
        self._vats = {}

    def vat_for(self, liquor):
        key = liquor.key()
        standing = self._vats.get(key)
        if standing is None:
            standing = Vat(liquor)
            self._vats[key] = standing
        return standing

    def immerse(self, bolt, liquor, minutes):
        return self.vat_for(liquor).dip(bolt, minutes)

    def overdye(self, bolt, liquor, minutes):
        return self.vat_for(liquor).dip(bolt, minutes)

    def sample(self, liquor, fibre):
        return self.vat_for(liquor).swatch(fibre)

    def standing(self):
        return tuple(self._vats.values())
