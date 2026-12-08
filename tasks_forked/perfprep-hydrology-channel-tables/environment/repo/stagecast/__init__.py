"""stagecast -- river-gauge telemetry frames for a single station.

A station reports its channels in a fixed order (the *layout*); every frame it
sends is a tuple of values positioned by that layout.
"""

from .layout import ChannelSpec, FrameLayout, LayoutError, normalise
from .frames import Frame, span
from .access import read_channel, snapshot, canonical_label
from .decode import FrameDecoder
from .rules import Threshold, Breach, RuleSet
from .report import Extremes, extremes, latest_snapshot, channel_names

__all__ = [
    "ChannelSpec", "FrameLayout", "LayoutError", "normalise",
    "Frame", "span",
    "read_channel", "snapshot", "canonical_label",
    "FrameDecoder",
    "Threshold", "Breach", "RuleSet",
    "Extremes", "extremes", "latest_snapshot", "channel_names",
]
