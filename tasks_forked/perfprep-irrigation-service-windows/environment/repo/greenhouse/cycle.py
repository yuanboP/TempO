# The per-cycle view of the manifold.

from .windows import service_window_for


class CycleView:
    def __init__(self, registry):
        self._rows = registry.catalogue()
        self._calendar = registry.calendar

    @property
    def calendar(self):
        return self._calendar

    def entry(self, valve_id):
        return self._rows[valve_id]

    def valve_ids(self):
        return sorted(self._rows)

    def manifolds(self):
        return sorted({row["manifold"] for row in self._rows.values()})

    def due_before(self, day):
        return sorted(
            valve_id
            for valve_id, row in self._rows.items()
            if service_window_for(row, self._calendar)[0] < day
        )
