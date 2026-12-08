"""Edge lofting: allowances, leech roach, luff draft, cloth run."""

import math
from dataclasses import dataclass


def round_half_up(value):
    return int(math.floor(value + 0.5))


def triangle_area(a, b, c):
    side = (a + b + c) / 2.0
    radicand = side * (side - a) * (side - b) * (side - c)
    if radicand <= 0:
        return 0.0
    return math.sqrt(radicand)


def camber_arc(chord_mm, camber_ratio, samples=48):
    """Polyline length of a circular-ish camber on a chord."""
    if chord_mm <= 0 or camber_ratio <= 0 or samples < 2:
        return float(chord_mm)
    sagitta = camber_ratio * chord_mm
    # Circle through the two chord ends and the mid-camber point.
    half = chord_mm / 2.0
    radius = (half * half + sagitta * sagitta) / (2.0 * sagitta)
    acc = 0.0
    prev = (0.0, 0.0)
    for step in range(1, samples + 1):
        t = step / samples
        x = chord_mm * t
        # Height of the circle above the chord at x.
        dx = x - half
        y = sagitta - radius + math.sqrt(max(radius * radius - dx * dx, 0.0))
        acc += math.hypot(x - prev[0], y - prev[1])
        prev = (x, y)
    return acc


def allowed_length(chord_mm, joined, seam_mm, tabling_mm):
    extra = seam_mm if joined else tabling_mm
    return chord_mm + extra


@dataclass(frozen=True)
class Measured:
    name: str
    luff_mm: int
    leech_mm: int
    foot_mm: int
    run_mm: int
    weight_g: int
    area_mm2: float


# Luff takes a shallow draft; leech takes a fuller roach. Foot is a straight tabling.
LUFF_CAMBER = 0.018
LEECH_CAMBER = 0.042


def measure_panel(panel, cloth, seam_mm, tabling_mm):
    luff_chord = allowed_length(
        panel.luff_mm, "luff" in panel.joins, seam_mm, tabling_mm
    )
    leech_chord = allowed_length(
        panel.leech_mm, "leech" in panel.joins, seam_mm, tabling_mm
    )
    foot = allowed_length(panel.foot_mm, "foot" in panel.joins, seam_mm, tabling_mm)

    luff = camber_arc(luff_chord, LUFF_CAMBER)
    leech = camber_arc(leech_chord, LEECH_CAMBER)

    area = triangle_area(luff, leech, foot)
    hoist = max(luff, leech)
    broads = max(1, int(math.ceil(foot / float(cloth.width_mm))))
    run = broads * hoist + (broads - 1) * seam_mm
    weight = area / 1_000_000.0 * cloth.grams_per_m2

    return Measured(
        name=panel.name,
        luff_mm=round_half_up(luff),
        leech_mm=round_half_up(leech),
        foot_mm=round_half_up(foot),
        run_mm=round_half_up(run),
        weight_g=round_half_up(weight),
        area_mm2=area,
    )
