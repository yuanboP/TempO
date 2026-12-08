"""Coils waiting on the walk."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Coil:
    tag: str
    length_m: float
    core_id: str = ""

    def __post_init__(self) -> None:
        if not self.tag:
            raise ValueError("coil tag is required")
        if self.length_m <= 0:
            raise ValueError("coil length must be positive")
