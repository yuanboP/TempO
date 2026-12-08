"""The two things a drilling programme records."""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Core:
    """One cylinder of rock.

    ``readings`` maps an oxide symbol to the raw counts the bench returned for
    it. Raw counts are not comparable between cores -- two cores of the same
    rock read differently depending on how much material went into the tray --
    so nothing outside :mod:`stratum.bench` should compare them directly.
    """

    core_id: str
    borehole: str
    depth_m: float
    readings: Dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Section:
    """A run of cores from one borehole, shallowest first."""

    borehole: str
    cores: List[Core] = field(default_factory=list)

    def sorted_cores(self):
        return sorted(self.cores, key=lambda c: (c.depth_m, c.core_id))
