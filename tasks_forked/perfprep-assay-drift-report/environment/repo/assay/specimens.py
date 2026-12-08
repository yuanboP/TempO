"""Specimens and the batches they arrive in."""

from dataclasses import dataclass, field
from typing import List

from .calibration import window_of


@dataclass(frozen=True)
class Specimen:
    ident: str
    window: str
    raw_counts: float
    nominal: float

    def __post_init__(self):
        window_of(self.window)


@dataclass
class Batch:
    ident: str
    specimens: List[Specimen] = field(default_factory=list)

    def add(self, specimen):
        self.specimens.append(specimen)
        return specimen

    def __len__(self):
        return len(self.specimens)

    def __iter__(self):
        return iter(self.specimens)


def batch_from_rows(ident, rows):
    """Build a batch from (ident, window, raw_counts, nominal) tuples."""
    batch = Batch(ident)
    for row in rows:
        batch.add(Specimen(*row))
    return batch
