"""Specimen and batch records as they arrive from the sample prep room."""

from dataclasses import dataclass, field
from typing import List

MATRICES = ("silicate", "sulphide", "oxide", "carbonate")


@dataclass(frozen=True)
class Specimen:
    tag: str
    mass_g: float
    matrix: str
    prep_code: int

    def __post_init__(self):
        if self.matrix not in MATRICES:
            raise ValueError("unknown matrix: %s" % self.matrix)
        if self.mass_g <= 0:
            raise ValueError("mass must be positive")


@dataclass(frozen=True)
class Batch:
    lot: str
    specimens: List[Specimen] = field(default_factory=list)

    def __len__(self):
        return len(self.specimens)

    def __iter__(self):
        return iter(self.specimens)

    def tags(self):
        return [s.tag for s in self.specimens]


def load_batch(lot, rows):
    """Build a Batch from prep-room rows of (tag, mass_g, matrix, prep_code)."""
    specimens = [Specimen(tag, float(mass), matrix, int(prep)) for tag, mass, matrix, prep in rows]
    return Batch(lot=lot, specimens=specimens)


def synthetic_batch(lot, count):
    """Deterministic filler batch used by the bench drills and the test suite."""
    rows = []
    for i in range(count):
        rows.append(
            (
                "%s-%03d" % (lot, i),
                12.0 + (i % 7) * 1.5,
                MATRICES[i % len(MATRICES)],
                100 + i * 3,
            )
        )
    return load_batch(lot, rows)
