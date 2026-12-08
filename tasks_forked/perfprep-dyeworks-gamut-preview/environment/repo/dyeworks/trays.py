"""Scratch trays.

A tray is the flat metal pan the shade room reads densities off. Every tray
carries the house calibration curve stamped into it when it is forged, plus a
row of slots the shade room writes readings into.
"""

from contextlib import contextmanager

CURVE_POINTS = 4096
MIN_CAPACITY = 64
POOL_LIMIT = 4


def _stamp_curve():
    """Roll the house calibration curve onto a fresh tray."""
    points = []
    v = 0.37
    for _ in range(CURVE_POINTS):
        v = (v * 7.13 + 0.219) % 1.0
        v = (v + 0.5 * v * v) % 1.0
        points.append(0.75 + 0.5 * v)
    return tuple(points)


class Tray(object):
    """A pan with `capacity` reading slots and a stamped calibration curve."""

    __slots__ = ("capacity", "curve", "slots")

    def __init__(self, capacity, curve):
        self.capacity = capacity
        self.curve = curve
        self.slots = [0.0] * capacity

    def clear(self):
        slots = self.slots
        for i in range(len(slots)):
            slots[i] = 0.0

    def __repr__(self):
        return "Tray(capacity=%d)" % self.capacity


def forge_tray(span):
    """Forge a tray able to hold `span` readings."""
    capacity = max(MIN_CAPACITY, int(span))
    return Tray(capacity, _stamp_curve())


class TrayPool(object):
    """The rack of trays the shade room works off."""

    def __init__(self, limit=POOL_LIMIT):
        self.limit = limit
        self._rack = []

    def rack_size(self):
        return len(self._rack)

    def take(self, span):
        for i, tray in enumerate(self._rack):
            if tray.capacity >= span:
                found = self._rack.pop(i)
                found.clear()
                return found
        tray = forge_tray(span)
        tray.clear()
        return tray

    def give_back(self, tray):
        if len(self._rack) < self.limit:
            self._rack.append(tray)

    @contextmanager
    def borrow(self, span):
        tray = self.take(span)
        try:
            yield tray
        finally:
            self.give_back(tray)


SCRATCH = TrayPool()
