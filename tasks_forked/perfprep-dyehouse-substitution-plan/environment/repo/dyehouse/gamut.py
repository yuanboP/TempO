"""Projection of a book onto cloth, and ranking against a target."""

from dataclasses import dataclass
from math import sqrt

from .substrate import SUBSTRATES, absorption, bleed

LADDER_STEPS = 16


@dataclass(frozen=True)
class Candidate:
    """One recipe at one strength, with its distance from a target."""

    recipe: str
    strength: float
    delta: float


class Gamut:
    """Every (recipe, strength) a book can put on each substrate."""

    __slots__ = ("by_substrate", "size")

    def __init__(self, by_substrate):
        self.by_substrate = by_substrate
        self.size = sum(len(v) for v in by_substrate.values())

    def points(self, substrate):
        return self.by_substrate.get(substrate, ())

    def __repr__(self):
        return "Gamut(%d points)" % self.size


def ladder(recipe):
    """The strengths a recipe is walked through when it is projected."""
    lo = recipe.min_strength
    hi = recipe.max_strength
    if LADDER_STEPS < 2 or hi <= lo:
        return [lo]
    step = (hi - lo) / (LADDER_STEPS - 1)
    return [lo + step * i for i in range(LADDER_STEPS)]


def project(recipe, strength, substrate):
    """Where a recipe at a strength lands on a substrate."""
    factors = absorption(substrate)
    lift = bleed(substrate)
    return tuple(
        min(1.0, recipe.channels[i] * strength * factors[i] + lift) for i in range(3)
    )


def delta(point, target):
    """Distance between a projected point and a target."""
    return sqrt(
        (point[0] - target[0]) ** 2
        + (point[1] - target[1]) ** 2
        + (point[2] - target[2]) ** 2
    )


def compile_gamut(book):
    """Project every recipe in the book onto every substrate."""
    by_substrate = {}
    for substrate in SUBSTRATES:
        by_substrate[substrate] = []
    for recipe in book:
        for strength in ladder(recipe):
            for substrate in SUBSTRATES:
                by_substrate[substrate].append(
                    (recipe.code, strength, project(recipe, strength, substrate))
                )
    for substrate in by_substrate:
        by_substrate[substrate].sort(key=lambda entry: (entry[2][0], entry[0]))
    return Gamut(by_substrate)


def rank_shades(gamut, lot):
    """Candidates for a lot, nearest first, one entry per recipe."""
    best = {}
    target = lot.target
    for code, strength, point in gamut.points(lot.substrate):
        d = delta(point, target)
        current = best.get(code)
        if current is None or d < current[1] - 1e-12:
            best[code] = (strength, d)
    ranked = [Candidate(code, s, d) for code, (s, d) in best.items()]
    ranked.sort(key=lambda c: (c.delta, c.recipe))
    return ranked


def best_shade(gamut, lot):
    """The nearest candidate for a lot, or None."""
    ranked = rank_shades(gamut, lot)
    return ranked[0] if ranked else None
