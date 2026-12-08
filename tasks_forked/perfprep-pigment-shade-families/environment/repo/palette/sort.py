"""Orderings and comparisons over a run of swatches."""

from .match import render_batch


def by_value(swatches, illuminant):
    """Swatches ordered light to dark, ties broken by bench code."""
    rendered = render_batch(swatches, illuminant)
    return sorted(swatches, key=lambda s: (rendered[s.code][1], s.code))


def drift(swatches, from_illuminant, to_illuminant):
    """How far each swatch shifts in value between two illuminants."""
    before = render_batch(swatches, from_illuminant)
    after = render_batch(swatches, to_illuminant)
    return {
        swatch.code: round(after[swatch.code][1] - before[swatch.code][1], 6)
        for swatch in swatches
    }
