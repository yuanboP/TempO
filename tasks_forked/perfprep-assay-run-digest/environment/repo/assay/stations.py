"""Sampling stations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Station:
    code: str
    station_class: str
    drift_ppm: float = 0.0
