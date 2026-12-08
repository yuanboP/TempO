"""Hat styles kept on the workroom card rack."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class Style:
    name: str
    crown_height_cm: float
    brim_width_cm: float
    tip_shape: str
    wire: str


STYLES: Dict[str, Style] = {
    "mourning": Style("mourning", 14.0, 7.5, "tapered", "willow"),
    "garden": Style("garden", 11.0, 12.0, "round", "cane"),
    "riding": Style("riding", 13.0, 6.0, "straight", "steel"),
}

# How a veil sits on each style: pin count and drop from the tip.
VEIL_ROWS: Dict[str, Dict[str, float]] = {
    "mourning": {"count": 8, "drop_cm": 1.5},
    "garden": {"count": 6, "drop_cm": 2.0},
    "riding": {"count": 10, "drop_cm": 1.0},
}

NEEDLE_SIZES = {
    "mourning": 9,
    "garden": 7,
    "riding": 8,
}


def get_style(name: str) -> Style:
    try:
        return STYLES[name]
    except KeyError:
        raise ValueError("unknown style: %s" % name) from None


def catalogue() -> Dict[str, Style]:
    return dict(STYLES)


def veil_row(name: str) -> Dict[str, float]:
    if name not in VEIL_ROWS:
        raise ValueError("unknown style: %s" % name)
    return dict(VEIL_ROWS[name])
