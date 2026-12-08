"""The vat floor: machines and the water they run on."""

from dataclasses import dataclass

from .errors import UnknownVat


@dataclass(frozen=True)
class Vat:
    """One dyeing machine."""

    vat_id: str
    capacity_kg: float
    hardness_ppm: float
    ceiling_c: float

    def holds(self, goods_kg):
        return goods_kg <= self.capacity_kg


class VatFloor:
    """Every machine in the shed, keyed by the id painted on it."""

    def __init__(self, vats=()):
        self._floor = {vat.vat_id: vat for vat in vats}

    def install(self, vat):
        self._floor[vat.vat_id] = vat
        return vat

    def vat(self, vat_id):
        """Return the Vat with ``vat_id``."""
        try:
            return self._floor[str(vat_id).strip().upper()]
        except KeyError:
            raise UnknownVat(vat_id) from None

    def ids(self):
        return sorted(self._floor)

    def fitting(self, goods_kg):
        return [self._floor[i] for i in self.ids() if self._floor[i].holds(goods_kg)]

    def __len__(self):
        return len(self._floor)
