"""Turning logger records into frames."""

from .frames import Frame
from .layout import normalise


class FrameDecoder:
    """Maps loosely-keyed logger records onto a layout's slots."""

    STAMP_KEYS = ("stamp", "t", "timestamp")

    def __init__(self, layout):
        self.layout = layout
        self.dropped = []

    def decode(self, records):
        index = self.layout.slot_index
        width = self.layout.width()
        frames = []
        for record in records:
            stamp = None
            values = [None] * width
            flags = set()
            for key, value in record.items():
                folded = normalise(key)
                if folded in self.STAMP_KEYS:
                    stamp = value
                    continue
                if folded == "flags":
                    flags.update(value)
                    continue
                slot = index.get(folded)
                if slot is None:
                    self.dropped.append(key)
                    continue
                values[slot] = value
            if stamp is None:
                raise ValueError("record without a stamp: %r" % (record,))
            frames.append(Frame(stamp=stamp, values=tuple(values), flags=frozenset(flags)))
        frames.sort(key=lambda frame: frame.stamp)
        return frames
