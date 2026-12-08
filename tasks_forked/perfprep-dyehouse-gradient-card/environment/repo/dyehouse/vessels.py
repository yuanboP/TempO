"""Mixing vessels and the vessel rack.

A vessel is a physical bath: it holds one slot of liquor per pigment channel
and a per-channel trim curve worked out from the bath geometry.
"""

from contextlib import contextmanager

CHANNELS = 6

RACK_LOAD = 1.0

TRIM_PASSES = 240


def _calibrate(channels):
    """Work out the trim curve for a bath of `channels` channels."""
    trim = []
    for c in range(channels):
        x = 1.0 + 0.05 * c
        target = 0.90 + 0.02 * c
        for _ in range(TRIM_PASSES):
            f = x * x * x - target * x - 0.125
            d = 3.0 * x * x - target
            if d == 0.0:
                break
            x = x - f / d
        trim.append(round(x, 9))
    return tuple(trim)


class Vessel:
    """One bath. Slots accumulate liquor until the vessel is reset."""

    __slots__ = ("channels", "slots", "trim", "strikes")

    def __init__(self, channels=CHANNELS):
        self.channels = channels
        self.slots = [0.0] * channels
        self.trim = _calibrate(channels)
        self.strikes = 0

    def reset(self):
        for i in range(self.channels):
            self.slots[i] = 0.0
        self.strikes = 0

    def is_clean(self):
        return self.strikes == 0 and not any(self.slots)


def make_vessel(channels=CHANNELS):
    """Build a vessel and bring it up to trim."""
    return Vessel(channels)


class VesselRack:
    """A rack of vessels that the floor shares between runs."""

    def __init__(self, channels=CHANNELS, standing=4):
        self.channels = channels
        self._free = [make_vessel(channels) for _ in range(standing)]
        self.grown = 0

    def __len__(self):
        return len(self._free)

    def take(self):
        if self._free:
            return self._free.pop()
        self.grown += 1
        return make_vessel(self.channels)

    def put_back(self, vessel):
        vessel.reset()
        self._free.append(vessel)

    @contextmanager
    def borrow(self):
        vessel = self.take()
        try:
            yield vessel
        finally:
            self.put_back(vessel)
