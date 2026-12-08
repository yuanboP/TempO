"""The melt shop register: every heat the plant currently holds."""

from . import assay
from .heats import UnknownHeat


class Foundry:
    """Holds the heats on the floor and answers questions about them."""

    def __init__(self, heats=()):
        self._heats = {}
        self._signatures = {}
        for heat in heats:
            self.register(heat)

    def register(self, heat):
        self._heats[heat.heat_id] = heat
        self._signatures.pop(heat.heat_id, None)
        return heat

    def heat(self, heat_id):
        try:
            return self._heats[heat_id]
        except KeyError:
            raise UnknownHeat(heat_id) from None

    def heats(self):
        return list(self._heats.values())

    def signature(self, heat):
        signature = self._signatures.get(heat.heat_id)
        if signature is None:
            signature = assay.compute_signature(heat)
            self._signatures[heat.heat_id] = signature
        return signature

    def stamp(self, heat):
        return self.signature(heat)[:6]

    def alloys(self):
        return sorted({heat.alloy for heat in self._heats.values()})
