"""The channel plan a station reports under."""

from dataclasses import dataclass
from functools import cached_property


class LayoutError(ValueError):
    """Raised when a layout cannot be built."""


def normalise(label):
    """Fold a channel label to the form layouts compare against.

    Labels arrive from loggers, spreadsheets and hand-typed config, so
    surrounding space, letter case and the three separators the field crews
    use interchangeably are all ignored.
    """
    folded = label.strip().lower()
    for separator in (" ", "-", "."):
        folded = folded.replace(separator, "_")
    while "__" in folded:
        folded = folded.replace("__", "_")
    return folded.strip("_")


@dataclass(frozen=True)
class ChannelSpec:
    """One reported quantity: its canonical name, its unit, its other names."""

    name: str
    unit: str
    aliases: tuple = ()


@dataclass(frozen=True)
class FrameLayout:
    """An ordered channel plan. Slot i of a frame belongs to channels[i]."""

    station: str
    channels: tuple

    def __post_init__(self):
        seen = set()
        for channel in self.channels:
            for label in (channel.name,) + tuple(channel.aliases):
                key = normalise(label)
                if not key:
                    raise LayoutError("blank label in channel %r" % (channel.name,))
                if key in seen:
                    raise LayoutError("label %r appears twice in %s" % (label, self.station))
                seen.add(key)

    @cached_property
    def slot_index(self):
        """Every label this layout answers to, folded, mapped to its slot."""
        index = {}
        for slot, channel in enumerate(self.channels):
            for label in (channel.name,) + tuple(channel.aliases):
                index[normalise(label)] = slot
        return index

    def slot_for(self, label):
        """Slot `label` occupies in a frame, or None if this layout lacks it."""
        target = normalise(label)
        for slot, channel in enumerate(self.channels):
            if normalise(channel.name) == target:
                return slot
            for alias in channel.aliases:
                if normalise(alias) == target:
                    return slot
        return None

    def spec_for(self, label):
        """The ChannelSpec `label` names, or None if this layout lacks it."""
        slot = self.slot_for(label)
        return None if slot is None else self.channels[slot]

    def width(self):
        return len(self.channels)
