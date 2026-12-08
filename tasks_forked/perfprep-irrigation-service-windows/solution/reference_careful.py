import io, os

SRC = '''# The bench reconcile loop.

from . import planner
from . import reporter
from .cycle import CycleView
from .windows import service_window_for


class IrrigationController:
    def __init__(self, registry, zones):
        self._registry = registry
        self._zones = zones

    def reconcile(self):
        view = CycleView(self._registry)
        lines = []
        for zone in self._zones:
            row = view.entry(zone.valve_id)
            duty = planner.duty_for(zone, row)
            window = service_window_for(row, view.calendar)
            line = reporter.zone_line(zone, row, duty)
            lines.append("%s service=%d-%d" % (line, window[0], window[1]))
        return lines

    def digest(self):
        view = CycleView(self._registry)
        return reporter.manifold_digest(self._zones, view)

    def due_list(self, day):
        view = CycleView(self._registry)
        return planner.zones_due_by(self._zones, view, day)
'''

path = os.path.join("greenhouse", "controller.py")
with io.open(path, "w") as handle:
    handle.write(SRC)
print("patched " + path)
