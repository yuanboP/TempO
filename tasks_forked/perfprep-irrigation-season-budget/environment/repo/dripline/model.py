"""Value types produced by the schedule compiler."""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

DAY_ORDER: Tuple[str, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


@dataclass(frozen=True)
class Window:
    """One uninterrupted period of a valve being open."""

    zone: str
    day: str
    start: int  # minutes past midnight
    minutes: int

    @property
    def end(self) -> int:
        return self.start + self.minutes

    def clock(self) -> str:
        return "%02d:%02d" % divmod(self.start, 60)


@dataclass
class ZonePlan:
    zone: str
    windows: List[Window] = field(default_factory=list)

    def minutes_on(self, day: str) -> int:
        return sum(w.minutes for w in self.windows if w.day == day)

    def total_minutes(self) -> int:
        return sum(w.minutes for w in self.windows)


@dataclass
class SchedulePlan:
    """A compiled schedule: every window, plus a per-zone view of them."""

    windows: List[Window] = field(default_factory=list)
    zones: Dict[str, ZonePlan] = field(default_factory=dict)

    def zone_ids(self) -> List[str]:
        return list(self.zones)

    def windows_on(self, day: str) -> List[Window]:
        return sorted(
            (w for w in self.windows if w.day == day), key=lambda w: (w.start, w.zone)
        )
