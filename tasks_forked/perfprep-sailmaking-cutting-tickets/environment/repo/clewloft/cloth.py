"""Bolt cloth a loft lays panels onto."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Cloth:
    """A named bolt: usable width and areal weight."""

    id: str
    width_mm: int
    grams_per_m2: int

    def __post_init__(self):
        if not self.id:
            raise ValueError("cloth id is required")
        if self.width_mm <= 0:
            raise ValueError("width_mm must be positive")
        if self.grams_per_m2 <= 0:
            raise ValueError("grams_per_m2 must be positive")
