"""Bench hardware: calibration and the pool of live benches."""

import math

from . import catalog


class Bench:
    """A bench that has been brought onto a profile and can take readings."""

    def __init__(self, profile, offset, gain):
        self.profile = profile
        self.offset = offset
        self.gain = gain

    def read(self, sample):
        return (sample.raw - self.offset) * self.gain

    def __repr__(self):
        return "<Bench %s offset=%.6f gain=%.6f>" % (
            self.profile.name,
            self.offset,
            self.gain,
        )


def calibrate(profile):
    """Bring a bench onto *profile* by sweeping its reference standards."""
    offset = 0.0
    gain = 1.0
    for tick, weight in profile.standards:
        for step in range(64):
            offset += math.sin(tick * weight + step * 0.001) / 4096.0
        gain += math.cos(tick) / 8192.0
    return Bench(profile, round(offset, 9), round(gain, 9))


class BenchPool:
    """Holds benches that are already on a profile, keyed by profile name."""

    def __init__(self):
        self._live = {}

    def lease(self, profile):
        bench = self._live.get(profile.name)
        if bench is None:
            bench = calibrate(profile)
            self._live[profile.name] = bench
        return bench

    def live_names(self):
        return sorted(self._live)

    def stand_down(self):
        self._live.clear()


BENCHES = BenchPool()


def bench_for(profile):
    """The bench currently standing on *profile*."""
    return BENCHES.lease(profile)
