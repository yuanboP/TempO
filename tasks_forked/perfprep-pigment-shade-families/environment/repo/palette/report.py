"""Printed output for the sample book."""

from .families import family_label, shade_key
from .match import render_batch


def sample_book(swatches, illuminant):
    """One row per swatch: code, family label, value."""
    rendered = render_batch(swatches, illuminant)
    rows = []
    for swatch in swatches:
        reading = rendered[swatch.code]
        rows.append((swatch.code, family_label(shade_key(reading)), reading[1]))
    return rows


def value_ladder(swatches, illuminant, steps=5):
    """Bench codes bucketed into ``steps`` equal slices of the value range."""
    rendered = render_batch(swatches, illuminant)
    if not rendered:
        return [[] for _ in range(steps)]
    values = [reading[1] for reading in rendered.values()]
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    ladder = [[] for _ in range(steps)]
    for swatch in swatches:
        slot = int((rendered[swatch.code][1] - lo) / span * steps)
        ladder[min(slot, steps - 1)].append(swatch.code)
    return [sorted(slot) for slot in ladder]
