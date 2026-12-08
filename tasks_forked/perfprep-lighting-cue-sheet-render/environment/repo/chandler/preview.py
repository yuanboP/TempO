"""Fade previews for a single tint."""

from .errors import UnknownTint


def fade_ramp(rig, tint, steps=8):
    swatch = rig.gamut.get(tint)
    if swatch is None:
        raise UnknownTint(tint)
    ramp = []
    for i in range(steps):
        factor = (i + 1) / float(steps)
        ramp.append(tuple(int(channel * factor) for channel in swatch.rgb))
    return ramp
