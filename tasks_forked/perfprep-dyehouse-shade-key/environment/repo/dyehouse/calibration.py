"""Bath calibration: expanded exhaustion curves and the keys derived from them."""

import math
from dataclasses import dataclass, replace

CURVE_RESOLUTION = 96
ANCHOR_COUNT = 12
BANDS = "ABCDEFGH"


@dataclass(frozen=True)
class CalibrationBundle:
    recipe_id: str
    code: str
    base_hue: int
    curve: tuple
    anchors: tuple
    tint: int = 0

    @property
    def peak(self):
        return max(self.curve)

    @property
    def floor(self):
        return min(self.curve)


def _anchors(curve, base_hue):
    stride = max(1, len(curve) // ANCHOR_COUNT)
    picked = []
    for i in range(0, len(curve), stride):
        window = curve[i : i + stride]
        picked.append(round(sum(window) / len(window) + base_hue * 0.001, 6))
    return tuple(picked[:ANCHOR_COUNT])


def build_bundle(recipe):
    """Expand a recipe's dwell sequence into a full exhaustion curve."""
    curve = []
    dwell = float(recipe.dwell) or 1.0
    for i in range(CURVE_RESOLUTION):
        phase = (i + 1) / CURVE_RESOLUTION
        acc = 0.0
        elapsed = 0.0
        for step in recipe.steps:
            elapsed += step.minutes
            share = elapsed / dwell
            weight = math.exp(-abs(phase - share) * 4.0)
            acc += step.load * weight * (1.0 + step.temperature / 200.0)
            acc += math.sin(phase * step.minutes) * step.load * 0.05
        curve.append(round(acc, 6))
    return CalibrationBundle(
        recipe_id=recipe.recipe_id,
        code=recipe.code,
        base_hue=recipe.base_hue,
        curve=tuple(curve),
        anchors=_anchors(curve, recipe.base_hue),
    )


def retint(bundle, tint_offset):
    """Shift an expanded curve by a lot's tint offset."""
    if tint_offset == 0:
        return bundle
    shift = tint_offset * 0.01
    curve = tuple(round(v + shift, 6) for v in bundle.curve)
    return replace(
        bundle,
        curve=curve,
        anchors=_anchors(curve, bundle.base_hue),
        tint=tint_offset,
    )


def blend_index(bundle):
    total = 0.0
    for i, value in enumerate(bundle.curve):
        total += value * ((i % 7) + 1)
    for i, anchor in enumerate(bundle.anchors):
        total += anchor * (i + 3)
    return int(abs(total) * 100) % 10000


def shade_key(bundle):
    index = blend_index(bundle)
    return "{}-{}{:04d}".format(bundle.code, BANDS[index % len(BANDS)], index)


def bath_volume(bundle, metres):
    return round(bundle.peak * metres * 0.014, 3)
