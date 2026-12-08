"""Bench objects: a specimen drawn from a melt, and the docket it arrived on."""

from dataclasses import dataclass

from .stratify import GroupedBatch


@dataclass(frozen=True)
class Specimen:
    tag: str
    alloy: str
    furnace: str
    mass_g: float
    drawn_shift: int


class Batch:
    """An ordered docket of specimens booked in together."""

    def __init__(self, docket, specimens):
        self.docket = docket
        self._specimens = tuple(specimens)

    def __len__(self):
        return len(self._specimens)

    def __iter__(self):
        return iter(self._specimens)

    def __getitem__(self, index):
        return self._specimens[index]

    def __repr__(self):
        return "Batch(docket=%r, n=%d)" % (self.docket, len(self._specimens))

    @property
    def specimens(self):
        return self._specimens

    def tags(self):
        return tuple(s.tag for s in self._specimens)

    def grouped(self, spec):
        """Group this batch along ``spec``."""
        return GroupedBatch(self, spec)
