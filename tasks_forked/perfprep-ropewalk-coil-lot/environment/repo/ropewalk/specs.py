"""Lay specifications and the plans / struck coils they produce."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .coils import Coil
    from .garnish import Garnish
    from .yarns import Yarn


@dataclass
class LaySpec:
    yarn: Yarn
    strands: int
    twist_dir: str
    twist_per_metre: float
    garnish: tuple[Garnish, ...] = ()
    bound_length: float | None = None

    def __post_init__(self) -> None:
        if self.strands < 2:
            raise ValueError("a lay needs at least two strands")
        if self.twist_dir not in ("S", "Z"):
            raise ValueError("twist_dir must be S or Z")
        if self.twist_per_metre <= 0:
            raise ValueError("twist_per_metre must be positive")
        self.garnish = tuple(self.garnish)

    def for_coil(self, coil: Coil) -> LaySpec:
        return LaySpec(
            yarn=self.yarn,
            strands=self.strands,
            twist_dir=self.twist_dir,
            twist_per_metre=self.twist_per_metre,
            garnish=self.garnish,
            bound_length=coil.length_m,
        )


@dataclass(frozen=True)
class WalkPlan:
    helix_pitch: float
    radius_mm: float
    strand_count: int
    twist_dir: str
    tension_knots: tuple[float, ...]
    garnish_map: dict[str, float]
    lay_mark: str
    bound_length: float | None = None


@dataclass(frozen=True)
class StruckCoil:
    tag: str
    length_m: float
    turns: float
    mean_tension: float
    lay_mark: str
    extras: dict = field(default_factory=dict)
