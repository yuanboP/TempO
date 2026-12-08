"""Firing plans -- what a compiled program looks like on the shop floor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

from . import programs

ELEMENT_KW = 10.8
IDLE_FRACTION = 0.18


@dataclass(frozen=True)
class Plan:
    digest: str
    steps: Tuple[programs.Step, ...]
    curve: Tuple[Tuple[float, float], ...]
    total_minutes: float
    peak_c: float
    hold_minutes: float
    energy_kwh: float

    @classmethod
    def of(cls, program: programs.Program) -> "Plan":
        return cls(
            digest=program.digest,
            steps=program.steps,
            curve=program.curve,
            total_minutes=program.total_minutes,
            peak_c=program.peak_c,
            hold_minutes=program.hold_minutes,
            energy_kwh=_energy_kwh(program),
        )

    @property
    def total_hours(self) -> float:
        return round(self.total_minutes / 60.0, 4)


def _energy_kwh(program: programs.Program) -> float:
    if not program.curve:
        return 0.0
    peak = program.peak_c or 1.0
    duty = 0.0
    for _, celsius in program.curve:
        duty += IDLE_FRACTION + (1.0 - IDLE_FRACTION) * (celsius / peak)
    minutes = programs.SAMPLE_MINUTES * duty
    return round(ELEMENT_KW * minutes / 60.0, 4)
