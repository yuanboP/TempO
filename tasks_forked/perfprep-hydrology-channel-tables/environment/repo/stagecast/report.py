"""Summaries over a run of frames."""

from dataclasses import dataclass

from .access import canonical_label, read_channel, snapshot
from .layout import normalise


@dataclass(frozen=True)
class Extremes:
    label: str
    low: float
    high: float
    low_stamp: int
    high_stamp: int


def channel_names(layout):
    """The layout's canonical channel names, in slot order."""
    return tuple(channel.name for channel in layout.channels)


def extremes(layout, frames, label):
    """Lowest and highest value of one channel over `frames`, or None."""
    slot = layout.slot_for(label)
    if slot is None:
        return None
    low = high = None
    low_stamp = high_stamp = None
    for frame in frames:
        if frame.suspect() or slot >= len(frame.values):
            continue
        value = frame.values[slot]
        if value is None:
            continue
        if low is None or value < low:
            low, low_stamp = value, frame.stamp
        if high is None or value > high:
            high, high_stamp = value, frame.stamp
    if low is None:
        return None
    return Extremes(canonical_label(layout, label), low, high, low_stamp, high_stamp)


def latest_snapshot(layout, frames, labels=None):
    """The last frame laid out by label, or an empty dict when there are none."""
    if not frames:
        return {}
    return snapshot(layout, frames[-1], labels)
