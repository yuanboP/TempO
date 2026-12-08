"""Axis rules that turn a specimen into the coordinates of a stratum."""

import bisect
from dataclasses import dataclass

ALLOY_FAMILIES = {
    "ni718": "nickel",
    "ni625": "nickel",
    "ni939": "nickel",
    "ti64": "titanium",
    "ti5553": "titanium",
    "al7075": "aluminium",
    "al2024": "aluminium",
    "ss316": "steel",
    "ss410": "steel",
    "cu101": "copper",
}

MASS_EDGES = (25.0, 120.0, 400.0)
MASS_BANDS = ("trace", "light", "standard", "heavy")

SHIFT_WINDOWS = {0: "night", 1: "day", 2: "day", 3: "swing"}


def alloy_family(code):
    return ALLOY_FAMILIES.get(str(code).strip().lower(), "unclassified")


def mass_band(mass_g):
    return MASS_BANDS[bisect.bisect_right(MASS_EDGES, float(mass_g))]

def shift_window(drawn_shift):
    return SHIFT_WINDOWS.get(drawn_shift, "unlogged")


AXES = {
    "family": lambda s: alloy_family(s.alloy),
    "band": lambda s: mass_band(s.mass_g),
    "window": lambda s: shift_window(s.drawn_shift),
    "furnace": lambda s: s.furnace.strip().upper(),
}


@dataclass(frozen=True)
class StratumSpec:
    """A tuple of axis names; together they name one stratum."""

    axes: tuple

    def __post_init__(self):
        if not self.axes:
            raise ValueError("a stratum spec needs at least one axis")
        unknown = [a for a in self.axes if a not in AXES]
        if unknown:
            raise KeyError("unknown axis: %s" % ", ".join(sorted(unknown)))

    def key_for(self, specimen):
        return tuple(AXES[axis](specimen) for axis in self.axes)

    def render(self, key):
        return " / ".join(key)
