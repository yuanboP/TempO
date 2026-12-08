"""Shade families -- how swatches are grouped for the sample book."""

from .match import render_one

VALUE_EDGES = (0.18, 0.34, 0.52, 0.71)


def shade_key(reading):
    """The grouping key a reading falls into."""
    peak, value, chroma = reading
    band = sum(1 for edge in VALUE_EDGES if value >= edge)
    tone = "neutral" if chroma < 0.6 else "chromatic"
    return (band, peak, tone)


def family_label(key):
    """Printed name of a family key, e.g. ``V2-B5-chromatic``."""
    band, peak, tone = key
    return "V%d-B%d-%s" % (band, peak, tone)


def family_of(swatch, illuminant):
    """Family label for one swatch, as printed on the bench-side lookup card."""
    return family_label(shade_key(render_one(swatch, illuminant)))
