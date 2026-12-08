"""Matching a submitted swatch against the shade card."""

from .blending import _charge, _draw
from .recipes import SHADE_CARD
from .vessels import RACK_LOAD, VesselRack

RACK = VesselRack()


def distance(a, b):
    return round(sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5, 9)


def reading_for(recipe, load):
    """The liquor a recipe would read at `load`, off the floor's rack."""
    with RACK.borrow() as vessel:
        _charge(vessel, recipe, load)
        return _draw(vessel)


def match_swatch(swatch, load=RACK_LOAD):
    """Closest shade-card entry to `swatch`, and how far off it sits."""
    best = None
    for name in sorted(SHADE_CARD):
        reading = reading_for(SHADE_CARD[name], load)
        d = distance(swatch, reading)
        if best is None or d < best[1]:
            best = (name, d)
    return best


def rank_swatch(swatch, load=RACK_LOAD):
    scored = []
    for name in sorted(SHADE_CARD):
        scored.append((distance(swatch, reading_for(SHADE_CARD[name], load)), name))
    scored.sort()
    return [name for _, name in scored]
