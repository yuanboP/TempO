"""Record types used across the intake assay pipeline."""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Parcel:
    """One weighed lot of feed material presented at the intake gate."""

    parcel_id: str
    grade_code: str
    mass_kg: float
    assays: Dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Verdict:
    """The outcome of running one parcel past a grade's rulebook."""

    parcel_id: str
    grade_code: str
    status: str
    flags: Tuple[str, ...]
    score: float


@dataclass(frozen=True)
class Manifest:
    """A truckload's worth of parcels handed over as a single document."""

    reference: str
    carrier: str
    parcels: List[Parcel] = field(default_factory=list)

    def grade_codes(self):
        seen = []
        for parcel in self.parcels:
            if parcel.grade_code not in seen:
                seen.append(parcel.grade_code)
        return seen
