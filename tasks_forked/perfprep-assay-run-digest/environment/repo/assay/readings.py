"""The raw datum coming off an instrument."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    analyte: str
    value: float
    unit: str
    sampled_at: str = ""

    def relabel(self, analyte):
        return Reading(analyte, self.value, self.unit, self.sampled_at)
