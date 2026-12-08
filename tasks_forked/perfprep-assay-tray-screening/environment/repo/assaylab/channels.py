"""Channels: one per reagent family, swept before it can be read."""

from .profiles import offset_for


class ChannelNotReady(RuntimeError):
    """Raised when a channel is read before its curve exists."""


def _response(x, family, profile):
    return profile.gain * x + offset_for(family) + 0.004 * x * x


def _interpolate(curve, x):
    if x <= curve[0][0]:
        return curve[0][1]
    if x >= curve[-1][0]:
        return curve[-1][1]
    lo, hi = 0, len(curve) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if curve[mid][0] <= x:
            lo = mid
        else:
            hi = mid
    x0, y0 = curve[lo]
    x1, y1 = curve[hi]
    if x1 == x0:
        return y0
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


class Channel:
    """A single reagent-family channel."""

    def __init__(self, family, profile):
        self.family = family
        self.profile = profile
        self._curve = None

    def calibrate(self):
        step = self.profile.span / self.profile.points
        curve = []
        x = 0.0
        for _ in range(self.profile.points + 1):
            curve.append((x, _response(x, self.family, self.profile)))
            x += step
        self._curve = tuple(curve)
        return self

    @property
    def ready(self):
        return self._curve is not None

    def read(self, sample):
        if self._curve is None:
            raise ChannelNotReady("channel %r has no curve" % (self.family,))
        return _interpolate(self._curve, sample.signal * sample.dilution)

    def __repr__(self):
        state = "ready" if self.ready else "cold"
        return "<Channel %s %s>" % (self.family, state)
