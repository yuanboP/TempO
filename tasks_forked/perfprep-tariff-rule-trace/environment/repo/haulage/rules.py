"""Tariff rule records."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

ANY_SERVICE = "any"


@dataclass(frozen=True)
class Rule:
    """One row of the published tariff table."""

    code: str
    selector: str
    service: str
    min_weight_kg: float
    rate_per_kg: float
    example: Tuple[str, str]

    def accepts_service(self, service):
        """True when this rule is offered for ``service``."""
        return self.service == ANY_SERVICE or self.service == service

    def charge(self, weight_kg):
        """The amount this rule charges for ``weight_kg``."""
        return round(self.rate_per_kg * float(weight_kg), 2)
