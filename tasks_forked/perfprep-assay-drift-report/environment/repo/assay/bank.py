"""The instrument bank: lamps, warmed channels, and the sessions using them."""

from contextlib import contextmanager
from itertools import count

from .calibration import load_table


class Channel:
    """A warmed optical channel bound to one lamp of the bank."""

    def __init__(self, serial, table):
        self.serial = serial
        self.table = table
        self.closed = False
        self.reads = 0

    def absorbance(self, specimen):
        if self.closed:
            raise RuntimeError("channel %d is closed" % self.serial)
        gain, offset = self.table[specimen.window]
        self.reads += 1
        return round(specimen.raw_counts * gain + offset, 4)

    def close(self):
        self.closed = True


class InstrumentBank:
    def __init__(self, lamps=4):
        self.lamps = lamps
        self.opened = 0
        self._serials = count(1)

    def open_channel(self):
        """Warm a lamp and hand back a channel carrying its coefficients."""
        serial = next(self._serials)
        channel = Channel(serial, load_table())
        self.opened += 1
        return channel

    @contextmanager
    def channel(self):
        handle = self.open_channel()
        try:
            yield handle
        finally:
            handle.close()


DEFAULT_BANK = InstrumentBank()
