from dataclasses import dataclass, field
from typing import Mapping, Tuple


@dataclass(frozen=True)
class GaugeLog:
    """Sparse staff readings for one pound across the circular's week."""

    station: str
    readings: Tuple[Tuple[int, float], ...]
    """(minutes_from_open, staff_mark) pairs, ordered by time."""


@dataclass(frozen=True)
class PoundSpec:
    id: str
    name: str
    datum_offset: float
    gauges: Tuple[GaugeLog, ...]


@dataclass(frozen=True)
class LockPlate:
    """Chamber geometry and per-pound notch corrections from the lock plate."""

    lock_id: str
    chamber_beam: float
    chamber_length: float
    notch: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Circular:
    """A week's gauge circular issued by the navigation authority."""

    id: str
    week: str
    interval_minutes: int
    horizon_minutes: int
    plate: LockPlate
    pounds: Tuple[PoundSpec, ...]

    def pound(self, pound_id: str) -> PoundSpec:
        for spec in self.pounds:
            if spec.id == pound_id:
                return spec
        raise KeyError(pound_id)

    def pound_ids(self) -> Tuple[str, ...]:
        return tuple(spec.id for spec in self.pounds)
