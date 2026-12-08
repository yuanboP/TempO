"""Records that describe a district and the water asked of it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Channel:
    """A single ditch, hanging off *parent* (None for the head gate)."""

    id: str
    parent: object
    capacity: int


@dataclass(eq=False)
class District:
    """A named district and the channels it is made of."""

    name: str
    channels: dict

    def head(self):
        for cid in sorted(self.channels):
            if self.channels[cid].parent is None:
                return cid
        raise ValueError("district %r has no head gate" % self.name)


@dataclass(frozen=True)
class Order:
    """A request for *volume* acre-feet to be put down *channel*."""

    channel: str
    volume: int
