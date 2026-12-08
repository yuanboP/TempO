"""Frame layout description for sonde telemetry streams.

A layout is a tree of groups; each group contributes one or more channels to
the flat wire order of a frame.
"""

from dataclasses import dataclass, field, replace


class UnknownChannel(KeyError):
    """Raised when a channel name does not appear in a layout."""


@dataclass(frozen=True)
class Channel:
    """A single measured quantity occupying one slot of a frame."""

    name: str
    unit: str = "count"
    gain: float = 1.0
    offset: float = 0.0

    def convert(self, raw):
        return raw * self.gain + self.offset


@dataclass
class Group:
    """A named run of channels, optionally repeated for multi-head sensors."""

    prefix: str
    members: list = field(default_factory=list)
    repeat: int = 1

    def expand(self, outer=""):
        out = []
        for bank in range(self.repeat):
            head = outer + self.prefix
            head = "%s%d." % (head, bank) if self.repeat > 1 else head + "."
            for member in self.members:
                if isinstance(member, Group):
                    out.extend(member.expand(head))
                else:
                    out.append(replace(member, name=head + member.name))
        return out


def expand_groups(groups, outer=""):
    """Walk a group tree and return its channels in wire order."""
    out = []
    for node in groups:
        if isinstance(node, Group):
            out.extend(node.expand(outer))
        else:
            out.append(replace(node, name=outer + node.name))
    return out


class FrameLayout:
    """The wire order of one telemetry frame."""

    def __init__(self, name, groups=()):
        self.name = name
        self.groups = list(groups)
        self._snapshot = None
        self._index = None

    # -- construction -------------------------------------------------

    def add(self, node):
        """Append a group or channel to the layout."""
        self.groups.append(node)
        self._snapshot = None
        self._index = None
        return self

    @property
    def channels(self):
        """Channels of the layout as the group tree currently stands."""
        return expand_groups(self.groups)

    def slot_of(self, name):
        """Wire position of ``name`` in the layout as it currently stands."""
        for slot, channel in enumerate(self.channels):
            if channel.name == name:
                return slot
        raise UnknownChannel(name)

    def channel_at(self, slot):
        """Channel occupying ``slot`` in the layout as it currently stands."""
        channels = self.channels
        if slot < 0 or slot >= len(channels):
            raise IndexError(slot)
        return channels[slot]

    # -- in-flight use ------------------------------------------------

    def snapshot(self):
        """Channel tuple for this layout, fixed on first use."""
        if self._snapshot is None:
            self._snapshot = tuple(self.channels)
        return self._snapshot

    def slot_index(self):
        """Mapping of channel name to wire position, fixed on first use."""
        if self._index is None:
            self._index = {c.name: i for i, c in enumerate(self.snapshot())}
        return self._index

    def width(self):
        return len(self.snapshot())

    def __repr__(self):
        return "FrameLayout(%r, %d groups)" % (self.name, len(self.groups))
