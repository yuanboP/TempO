
"""The stage series handed back by the archive."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Series:
    """Stage samples for one gauge, clipped to one window."""

    gauge_id: str
    window: tuple
    samples: tuple

    def minutes(self):
        return [minute for minute, _ in self.samples]

    def values(self):
        return [stage for _, stage in self.samples]

    def peak(self):
        values = self.values()
        return max(values) if values else None
