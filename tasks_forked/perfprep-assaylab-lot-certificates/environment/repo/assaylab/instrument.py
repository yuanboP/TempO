"""Analyzers and the calibration ladder they run before they can read."""

from dataclasses import dataclass

_METHOD_SEEDS = {
    "uv": 3,
    "ir": 5,
    "ms": 7,
    "nmr": 11,
    "ph": 13,
}


def ladder_for(method, points, blank_offset):
    """Walk the calibration ladder for `method` and return its rungs."""
    seed = _METHOD_SEEDS.get(method, 2)
    rungs = []
    level = blank_offset
    for step in range(1, points + 1):
        level = ((level * seed + step) % 97.0) / 97.0
        rungs.append(round(level, 6))
    return tuple(rungs)


@dataclass(frozen=True)
class Reading:
    sample_id: str
    method: str
    value: float


class Analyzer:
    """A single-method analyzer. It reads nothing until its ladder is standing."""

    def __init__(self, method, config):
        self.method = method
        self.config = config
        self.ladder = None

    def prime(self):
        self.ladder = ladder_for(
            self.method, self.config.ladder_points, self.config.blank_offset
        )
        return self.ladder

    @property
    def primed(self):
        return self.ladder is not None

    def span(self):
        if self.ladder is None:
            raise RuntimeError("analyzer for {0} is not primed".format(self.method))
        return sum(self.ladder) / len(self.ladder)

    def measure(self, sample):
        if sample.method != self.method:
            raise ValueError(
                "sample {0} is not a {1} sample".format(sample.sample_id, self.method)
            )
        value = sample.raw * sample.dilution * (1.0 + self.span())
        value -= self.config.blank_offset
        return Reading(sample.sample_id, sample.method, round(value, 6))
