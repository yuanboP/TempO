"""A slug is one line of type ready to drop into a galley."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Slug:
    text: str
    style: str
    width_pts: float
    measure_pts: float
