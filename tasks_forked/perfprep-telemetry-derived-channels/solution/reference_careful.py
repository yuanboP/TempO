"""Apply the derived-channel feature to sondelink/decode.py."""

import io
import os

SOURCE = '''"""Turn raw frames into named readings."""

from dataclasses import dataclass

from .frames import check_width
from .layout import UnknownChannel


@dataclass(frozen=True)
class Reading:
    name: str
    value: float
    unit: str


@dataclass(frozen=True)
class Derived:
    """A quantity computed per frame from other channels of the layout."""

    name: str
    unit: str
    sources: tuple
    fn: object


class FrameDecoder:
    """Decode frames of one layout into readings.

    ``select`` restricts the output to the named channels, in the order they
    are named; the default emits every channel in wire order.  ``derived``
    appends one computed reading per :class:`Derived` spec.
    """

    def __init__(self, layout, select=None, derived=()):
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
        self._derived = []
        for spec in derived:
            wired = []
            for name in spec.sources:
                if name not in index:
                    raise UnknownChannel(name)
                slot = index[name]
                wired.append((slot, channels[slot]))
            self._derived.append((spec, tuple(wired)))

    def decode(self, frame):
        check_width(frame, self.width)
        out = []
        for slot, channel in self._plan:
            out.append(Reading(channel.name, channel.convert(frame[slot]), channel.unit))
        for spec, wired in self._derived:
            values = [channel.convert(frame[slot]) for slot, channel in wired]
            out.append(Reading(spec.name, spec.fn(*values), spec.unit))
        return out

    def decode_all(self, frames):
        return [self.decode(frame) for frame in frames]
'''

path = os.path.join("sondelink", "decode.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(SOURCE)
print("patched " + path)
