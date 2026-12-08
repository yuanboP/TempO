"""Heats and the buttons drilled from them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    sample_id: str
    position: int


@dataclass(frozen=True)
class Heat:
    heat_id: str
    grade: str
    samples: tuple

    def sample_ids(self):
        return [sample.sample_id for sample in self.samples]


def heat_from_ids(heat_id, grade, sample_ids):
    samples = tuple(Sample(sid, i) for i, sid in enumerate(sample_ids))
    return Heat(heat_id, grade, samples)
