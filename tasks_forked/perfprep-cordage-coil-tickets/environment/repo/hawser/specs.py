"""Fiber families, locked cordage specs, and finished coils."""

from __future__ import annotations

from dataclasses import dataclass

FIBER_FAMILIES = ("hemp", "manila", "sisal", "nylon", "polyester")
LAY_HANDS = ("Z", "S")

# Packing fraction of the rope cross-section occupied by fiber.
PACKING = {
    "hemp": 0.72,
    "manila": 0.70,
    "sisal": 0.68,
    "nylon": 0.91,
    "polyester": 0.89,
}

# Apparent density of the fiber, grams per cubic centimetre.
DENSITY = {
    "hemp": 1.48,
    "manila": 1.45,
    "sisal": 1.33,
    "nylon": 1.14,
    "polyester": 1.38,
}


class FiberMismatch(ValueError):
    """Coil fiber does not match the job's cordage spec."""


@dataclass(frozen=True)
class CordSpec:
    fiber: str
    strand_count: int
    yarn_tex: int
    twist_tpm: float
    diameter_mm: float
    lay: str
    tarred: bool
    target_break_kg: float

    def __post_init__(self) -> None:
        if self.fiber not in FIBER_FAMILIES:
            raise ValueError(f"unknown fiber {self.fiber!r}")
        if self.lay not in LAY_HANDS:
            raise ValueError(f"lay must be Z or S, got {self.lay!r}")
        if self.strand_count < 3:
            raise ValueError("cordage needs at least three strands")
        if self.yarn_tex <= 0:
            raise ValueError("yarn_tex must be positive")
        if self.twist_tpm <= 0:
            raise ValueError("twist_tpm must be positive")
        if self.diameter_mm <= 0:
            raise ValueError("diameter_mm must be positive")
        if self.target_break_kg <= 0:
            raise ValueError("target_break_kg must be positive")


@dataclass(frozen=True)
class Coil:
    tag: str
    length_m: float
    mass_kg: float
    fiber: str

    def __post_init__(self) -> None:
        if not self.tag:
            raise ValueError("coil tag is required")
        if self.length_m <= 0:
            raise ValueError("coil length_m must be positive")
        if self.mass_kg <= 0:
            raise ValueError("coil mass_kg must be positive")
        if self.fiber not in FIBER_FAMILIES:
            raise ValueError(f"unknown fiber {self.fiber!r}")
