from .rod import cut_rod


class Gauge(object):
    def __init__(self, cellar):
        self.cellar = cellar
        self._rods = {}

    def rod_for(self, aisle):
        rod = self._rods.get(aisle)
        if rod is None:
            rod = cut_rod(self.cellar, aisle)
            self._rods[aisle] = rod
        return rod

    def close(self):
        for rod in self._rods.values():
            rod.dry()
        self._rods = {}
