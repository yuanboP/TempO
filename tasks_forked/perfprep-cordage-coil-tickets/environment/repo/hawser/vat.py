"""Tar vat used after closing when the spec is tarred."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TarVat:
    temp_c: float
    level_l: float

    def can_soak(self, minutes: float) -> bool:
        if minutes <= 0:
            return True
        return self.temp_c >= 85.0 and self.level_l >= 40.0
