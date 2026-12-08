"""The optical bench itself."""

import math


class BenchNotReady(RuntimeError):
    """Raised when a bench is read before it is trimmed, or after it is shut."""


class Bench:
    """One optical bench, trimmed for exactly one profile."""

    def __init__(self, profile):
        self.profile = profile
        self._trim = None
        self._shut = False
        self.reads = 0

    def calibrate(self):
        """Run the trim sweep for this bench's profile."""
        profile = self.profile
        acc = 0.0
        for step in range(profile.warm_cycles):
            acc += math.sin((step + 1) * profile.gain) * math.cos(step * profile.offset)
        self._trim = round(profile.offset + acc / profile.warm_cycles, 6)
        return self._trim

    @property
    def trim(self):
        return self._trim

    def read(self, sample):
        """Return the graded reading for one sample on this bench's channel."""
        if self._shut:
            raise BenchNotReady("bench for %r is shut" % self.profile.name)
        if self._trim is None:
            raise BenchNotReady("bench for %r is not trimmed" % self.profile.name)
        raw = sample.counts.get(self.profile.channel, 0)
        self.reads += 1
        return round(raw * self.profile.gain + self._trim, 4)

    def shut(self):
        self._shut = True

    @property
    def is_shut(self):
        return self._shut
