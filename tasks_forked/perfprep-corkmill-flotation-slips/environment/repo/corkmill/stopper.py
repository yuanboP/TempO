"""Stoppers leaving the punch bench."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stopper:
    mark: str
    stand_id: str
    buoyancy: float
    moisture: float
    diameter_mm: int
    length_mm: int
