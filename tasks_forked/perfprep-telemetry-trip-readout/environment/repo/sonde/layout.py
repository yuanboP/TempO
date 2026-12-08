"""Tool-string layouts: the channel table a sonde reports on the wire."""

from dataclasses import dataclass
from functools import cached_property


@dataclass(frozen=True)
class Channel:
    """One measurement a sonde puts in every frame."""

    name: str
    code: str
    width: int
    scale: float = 1.0
    zero: float = 0.0
    signed: bool = False


@dataclass(frozen=True)
class Slot:
    """Where a channel sits inside a frame payload, and how to scale it."""

    offset: int
    width: int
    scale: float
    zero: float
    signed: bool


def compute_slots(channels):
    """Byte slots for `channels`, keyed by channel name.

    Sondes pack widest-first so every reading lands on its natural boundary;
    the declaration order only breaks ties between equal widths.
    """
    order = sorted(range(len(channels)), key=lambda i: (-channels[i].width, i))
    placed = {}
    cursor = 0
    for i in order:
        ch = channels[i]
        cursor += (-cursor) % ch.width
        placed[ch.name] = Slot(cursor, ch.width, ch.scale, ch.zero, ch.signed)
        cursor += ch.width
    return placed


def compute_codes(channels):
    """Sonde code -> channel name for `channels`."""
    return {ch.code: ch.name for ch in channels}


class ToolString(object):
    """A named stack of sondes, declaring the channels one frame carries."""

    def __init__(self, name, channels):
        self.name = name
        self.channels = tuple(channels)

    @cached_property
    def slots(self):
        """Byte slots for this tool string, keyed by channel name."""
        return compute_slots(self.channels)

    @cached_property
    def codes(self):
        """Sonde code -> channel name for this tool string."""
        return compute_codes(self.channels)

    @cached_property
    def frame_width(self):
        """Payload length of one frame, padded to a four-byte boundary."""
        end = max(s.offset + s.width for s in self.slots.values())
        return end + (-end % 4)

    def __len__(self):
        return len(self.channels)

    def __repr__(self):
        return "ToolString(%r, %d channels)" % (self.name, len(self.channels))


def resolve_channel(channels, ref):
    """Return ``(name, slot)`` for `ref`, a channel name or a sonde code."""
    slots = compute_slots(channels)
    if ref in slots:
        return ref, slots[ref]
    name = compute_codes(channels)[ref]
    return name, slots[name]
