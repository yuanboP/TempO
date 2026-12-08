"""Turn raw frames into named readings."""

from dataclasses import dataclass

from .frames import check_width
from .layout import UnknownChannel


@dataclass(frozen=True)
class Reading:
    name: str
    value: float
    unit: str


class FrameDecoder:
    """Decode frames of one layout into readings.

    ``select`` restricts the output to the named channels, in the order they
    are named; the default emits every channel in wire order.
    """

    def __init__(self, layout, select=None):
        self.layout = layout
        self.width = layout.width()
        channels = layout.snapshot()
        index = layout.slot_index()
        if select is None:
            self._plan = [(slot, channels[slot]) for slot in range(len(channels))]
        else:
            self._plan = []
            for name in select:
                if name not in index:
                    raise UnknownChannel(name)
                slot = index[name]
                self._plan.append((slot, channels[slot]))

    def decode(self, frame):
        check_width(frame, self.width)
        out = []
        for slot, channel in self._plan:
            out.append(Reading(channel.name, channel.convert(frame[slot]), channel.unit))
        return out

    def decode_all(self, frames):
        return [self.decode(frame) for frame in frames]
