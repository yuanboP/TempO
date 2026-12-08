"""Servings and worming placed along a laid rope."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Garnish:
    kind: str
    station: float

    def __post_init__(self) -> None:
        if not self.kind:
            raise ValueError("garnish kind is required")
        if not 0.0 <= self.station <= 1.0:
            raise ValueError("garnish station must sit on the unit interval")
