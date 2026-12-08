"""Record types passed around the assay package."""

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class GradeStop:
    """One control point of a deposit grade curve."""

    depth_m: float
    cutoff_ppm: float
    tolerance_ppm: float


@dataclass(frozen=True)
class Deposit:
    """A registered ore body and the assay channels logged against it."""

    deposit_id: str
    name: str
    stops: Tuple[GradeStop, ...]
    channels: Tuple[str, ...]

    def depth_range(self):
        return (self.stops[0].depth_m, self.stops[-1].depth_m)


@dataclass(frozen=True)
class Interval:
    """A single cut of core with a measured grade."""

    interval_id: str
    from_m: float
    to_m: float
    grade_ppm: float
    method: Optional[str] = None

    def midpoint_m(self):
        return (self.from_m + self.to_m) / 2.0


@dataclass(frozen=True)
class Batch:
    """Intervals submitted together against one deposit."""

    batch_id: str
    deposit_id: str
    default_method: str
    intervals: Tuple[Interval, ...]

    def method_for(self, interval):
        return interval.method or self.default_method


@dataclass(frozen=True)
class Verdict:
    """The outcome recorded against a batch or an interval."""

    subject: str
    status: str
    detail: str
