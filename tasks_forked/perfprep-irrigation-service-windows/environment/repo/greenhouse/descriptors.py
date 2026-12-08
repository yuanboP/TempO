# Hydrated view of a single valve, for operator-facing tools.

from .windows import service_window_for, render_window


class ValveDescriptor:
    def __init__(self, row, calendar):
        self._row = dict(row)
        self._calendar = calendar

    @property
    def valve_id(self):
        return self._row["valve_id"]

    @property
    def manifold(self):
        return self._row["manifold"]

    @property
    def nominal_flow(self):
        return self._row["nominal_flow"]

    @property
    def service_window(self):
        return service_window_for(self._row, self._calendar)

    def summary(self):
        return "%s@%s flow=%s service=%s" % (
            self.valve_id,
            self.manifold,
            self.nominal_flow,
            render_window(self.service_window),
        )
