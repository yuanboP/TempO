"""Value types for an expanded firing curve."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Step:
    """One minute of a firing: the setpoint the controller should hold."""

    minute: int
    target_c: float


@dataclass(frozen=True)
class CompiledProfile:
    """A firing profile expanded into per-minute setpoints."""

    name: str
    steps: Tuple[Step, ...]
    total_minutes: int
    peak_c: int

    @property
    def peak_minute(self) -> int:
        best = self.steps[0]
        for step in self.steps:
            if step.target_c > best.target_c:
                best = step
        return best.minute

    @property
    def cooling_minutes(self) -> int:
        return self.total_minutes - self.peak_minute

    def setpoint_at(self, minute: int) -> float:
        if minute < 0:
            raise ValueError("minute must not be negative")
        if minute >= len(self.steps):
            return self.steps[-1].target_c
        return self.steps[minute].target_c
