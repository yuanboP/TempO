"""Lots and the samples drawn from them."""

from dataclasses import dataclass, field

from .profiles import CHANNELS


@dataclass(frozen=True)
class Sample:
    """One drawn sample and its raw counts per optical channel."""

    sample_id: str
    counts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Lot:
    """An intake lot with its draw order preserved."""

    lot_id: str
    samples: tuple = ()

    def ids(self):
        return [sample.sample_id for sample in self.samples]

    def find(self, sample_id):
        for sample in self.samples:
            if sample.sample_id == sample_id:
                return sample
        raise KeyError(sample_id)

    def __len__(self):
        return len(self.samples)


def synthetic_lot(lot_id, size, seed=7):
    """Build a repeatable lot for bench room drills and fixtures."""
    state = seed
    samples = []
    for index in range(size):
        counts = {}
        for channel in CHANNELS:
            state = (state * 1103515245 + 12345) % 2147483648
            counts[channel] = 200 + state % 1400
        samples.append(Sample("%s-%03d" % (lot_id, index), counts))
    return Lot(lot_id, tuple(samples))
