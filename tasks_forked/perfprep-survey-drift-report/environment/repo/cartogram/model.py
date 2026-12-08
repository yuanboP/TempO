"""Value types for a survey sheet."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

BANDS = ("arable", "pasture", "wetland", "timber", "fallow")


@dataclass(frozen=True)
class Parcel:
    """A single surveyed parcel on a sheet."""

    tag: str
    band: str
    weight: int

    def rebanded(self, band: str) -> "Parcel":
        return Parcel(self.tag, band, self.weight)

    def reweighed(self, weight: int) -> "Parcel":
        return Parcel(self.tag, self.band, weight)


@dataclass(frozen=True)
class Sheet:
    """An immutable revision of a survey: an ordered run of parcels."""

    revision: str
    parcels: Tuple[Parcel, ...]

    @classmethod
    def of(cls, revision: str, parcels: Iterable[Parcel]) -> "Sheet":
        return cls(revision, tuple(parcels))

    def __len__(self) -> int:
        return len(self.parcels)

    def __iter__(self):
        return iter(self.parcels)

    def extended(self, parcels: Iterable[Parcel]) -> "Sheet":
        return Sheet(self.revision, self.parcels + tuple(parcels))


def total_weight(parcels: Iterable[Parcel]) -> int:
    return sum(parcel.weight for parcel in parcels)


def first_band(parcels: Iterable[Parcel]) -> Optional[str]:
    for parcel in parcels:
        return parcel.band
    return None
