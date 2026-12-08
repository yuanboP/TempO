"""Harvest tickets written when a pond is drawn against a bound plan."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HarvestTicket:
    pond_name: str
    harvested_kg: float
    final_baume: float
    hours: float
    rake_passes: int
    bittern_m3: float
    grade: str
    stages_run: int
