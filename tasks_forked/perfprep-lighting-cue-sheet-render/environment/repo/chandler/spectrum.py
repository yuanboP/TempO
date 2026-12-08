"""Gamut construction.

A profile carries raw channel curves.  The console addresses colour by tint name,
so the curves are expanded into a full table of named swatches.
"""

import math
from dataclasses import dataclass

FAMILIES = ("amber", "cyan", "rose", "moss", "slate", "ivory")
STEPS = 32
TINT_NAMES = tuple("%s-%02d" % (family, i)
                   for family in FAMILIES
                   for i in range(1, STEPS + 1))


@dataclass(frozen=True)
class Swatch:
    name: str
    family: str
    step: int
    rgb: tuple
    hex: str


def _weight(step, k):
    return math.cos(step * 0.37 + k * 0.11)


def _channel(curve, step):
    acc = 0.0
    for k, point in enumerate(curve):
        acc += point * _weight(step, k)
    return acc


def _to_rgb(levels, gain):
    out = []
    for value in levels:
        scaled = (value * gain) % 1.0
        out.append(int(scaled * 255.0) & 0xFF)
    while len(out) < 3:
        out.append(0)
    return tuple(out[:3])


def build_gamut(profile):
    gamut = {}
    for name in TINT_NAMES:
        family, index = name.split("-")
        step = int(index)
        levels = [_channel(curve, step) for curve in profile.curves]
        rgb = _to_rgb(levels, profile.gain)
        gamut[name] = Swatch(name, family, step, rgb, "#%02X%02X%02X" % rgb)
    return gamut
