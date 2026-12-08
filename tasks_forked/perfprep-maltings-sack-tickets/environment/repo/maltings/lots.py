"""Barley deliveries and the steep books that follow them down the floor."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BarleyLot:
    """One wagon of barley as it arrived at the malt-house door."""

    mark: str
    variety: str
    moisture: float
    protein: float


@dataclass(frozen=True)
class SteepBook:
    """How a lot was wetted, aired, floored, and kilned."""

    lot: BarleyLot
    wet_hours: int
    air_rests: tuple[int, ...]
    floor_days: int
    kiln_curve: tuple[tuple[int, int], ...]
