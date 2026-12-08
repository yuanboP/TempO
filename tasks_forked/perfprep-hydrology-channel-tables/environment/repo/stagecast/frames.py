"""Frames: one reading sweep of a station."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Frame:
    """Values positioned by a FrameLayout, plus the logger's stamp."""

    stamp: int
    values: tuple
    flags: frozenset = field(default_factory=frozenset)

    def suspect(self):
        return "suspect" in self.flags


def span(frames):
    """(first stamp, last stamp) over `frames`, or None when there are none."""
    if not frames:
        return None
    stamps = [frame.stamp for frame in frames]
    return (min(stamps), max(stamps))
