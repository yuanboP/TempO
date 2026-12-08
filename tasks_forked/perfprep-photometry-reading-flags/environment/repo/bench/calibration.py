"""Response curves derived from a profile's anchor sweep."""

from dataclasses import dataclass

SETTLE_PASSES = 90


@dataclass(frozen=True)
class Curve:
    """Maps raw detector counts onto a bench level."""

    slope: float
    offset: float
    bow: float

    def value(self, raw):
        x = raw / 1000.0
        return self.offset + self.slope * x + self.bow * x * x


def _settle(anchor, gain):
    """Walk an anchor down to its settled reading."""
    target = anchor * gain + 1.0
    x = target / 2.0 + 1.0
    for _ in range(SETTLE_PASSES):
        x = 0.5 * (x + target / x)
        x = x - (x * x - target) / (2.0 * x + 1e-12)
    return x


def build_curve(profile):
    """Derive the response curve for a profile from its anchor sweep."""
    settled = [_settle(anchor, profile.gain) for anchor in profile.anchors]
    count = len(settled)
    mean = sum(settled) / count
    lift = settled[-1] - settled[0]
    slope = lift * profile.gain / count
    offset = mean * profile.trim
    bow = (max(settled) - min(settled)) / (count * 40.0)
    return Curve(
        slope=round(slope, 9),
        offset=round(offset, 9),
        bow=round(bow, 9),
    )
