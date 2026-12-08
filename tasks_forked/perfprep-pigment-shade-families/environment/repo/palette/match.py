"""Rendering swatches under an illuminant."""

from . import spectra
from .spectra import BANDS, PIGMENTS


def _project(swatch, bank):
    """Reduce one swatch to (peak band, value, chroma) under a compiled bank."""
    parts = swatch.total_parts() or 1
    mix = [0.0] * BANDS
    for name, weight in swatch.pigments:
        reflectance = PIGMENTS[name]
        share = weight / parts
        for i in range(BANDS):
            mix[i] += reflectance[i] * share
    lit = [mix[i] * bank[i] for i in range(BANDS)]
    peak = max(range(BANDS), key=lambda i: lit[i])
    trough = min(range(BANDS), key=lambda i: lit[i])
    value = round(sum(lit) / 100.0, 6)
    chroma = round((lit[peak] - lit[trough]) / 10.0, 6)
    return (peak, value, chroma)


def render_batch(swatches, illuminant):
    """Readings for a run of swatches, keyed by bench code."""
    bank = spectra.compile_lightbank(illuminant)
    return {swatch.code: _project(swatch, bank) for swatch in swatches}


def render_one(swatch, illuminant):
    """Reading for a single swatch."""
    return render_batch([swatch], illuminant)[swatch.code]
