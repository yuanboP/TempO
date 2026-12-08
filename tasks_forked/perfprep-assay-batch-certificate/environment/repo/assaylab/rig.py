"""The instrument rig: three detector channels behind one bench controller.

A rig is inert until it is warmed. Warming brings each channel up to its
working set point and locks the calibration in; after that the channels stay
live for as long as the rig is held open and every specimen presented to the
rig is read on the same channels.
"""

from contextlib import contextmanager
from dataclasses import dataclass

CHANNELS = ("optical", "gravimetric", "thermal")


class RigNotWarm(RuntimeError):
    """Raised when a specimen is presented to a rig whose channels are cold."""


@dataclass(frozen=True)
class Calibration:
    lamp: float = 0.40
    balance: float = -0.15
    furnace: float = 0.90
    house: str = "north-bench"

    def offset_for(self, channel):
        return {"optical": self.lamp, "gravimetric": self.balance, "thermal": self.furnace}[channel]


DEFAULT_CALIBRATION = Calibration()


class Channel:
    """One live detector channel. Holds its set point between reads."""

    __slots__ = ("name", "offset", "reads")

    def __init__(self, name, calibration):
        self.name = name
        self.offset = calibration.offset_for(name)
        self.reads = 0

    def read(self, specimen):
        self.reads += 1
        h = (specimen.prep_code * 31 + len(specimen.tag) * 7 + int(specimen.mass_g * 10)) % 997
        return round((h % 250) / 10.0 + self.offset, 3)

    def park(self):
        self.reads = 0


class InstrumentRig:
    """Bench controller owning the live channels."""

    def __init__(self, calibration=None):
        self.calibration = calibration or DEFAULT_CALIBRATION
        self._channels = {}
        self.warmings = 0

    @property
    def is_warm(self):
        return bool(self._channels)

    def warm(self):
        """Bring every channel to its set point and lock the calibration in."""
        for name in CHANNELS:
            self._channels[name] = Channel(name, self.calibration)
        self.warmings += 1
        return self

    def read(self, specimen):
        if not self._channels:
            raise RigNotWarm("rig channels are cold; warm the rig before reading")
        return {name: ch.read(specimen) for name, ch in self._channels.items()}

    def channel_reads(self):
        return {name: ch.reads for name, ch in self._channels.items()}

    def shutdown(self):
        for ch in self._channels.values():
            ch.park()
        self._channels = {}


@contextmanager
def open_rig(calibration=None):
    """Hold a warmed rig open for the duration of the block."""
    rig = InstrumentRig(calibration)
    rig.warm()
    try:
        yield rig
    finally:
        rig.shutdown()
