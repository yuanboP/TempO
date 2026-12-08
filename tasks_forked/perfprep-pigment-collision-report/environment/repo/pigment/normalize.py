"""Reduce raw spectrometer readings to a bench signature."""

from .swatch import BAND_COUNT

ILLUMINANT = (
    1.04, 0.98, 1.11, 0.93, 1.07, 1.00,
    0.96, 1.13, 0.89, 1.02, 1.08, 0.95,
)

SMOOTHING_PASSES = 3
BUCKET_WIDTH = 6
GLOSS_STEP = 10


def _under_illuminant(bands):
    return [bands[index] * ILLUMINANT[index] for index in range(BAND_COUNT)]


def _smooth(curve):
    for _ in range(SMOOTHING_PASSES):
        curve = [
            (curve[index - 1] + curve[index] + curve[index] + curve[(index + 1) % BAND_COUNT]) / 4.0
            for index in range(BAND_COUNT)
        ]
    return curve


def spectral_signature(swatch):
    """The bench signature of one swatch.

    Two swatches carry the same signature when their reflectance curves
    have the same shape and their sheen falls in the same step, whatever
    the absolute brightness of the readings.
    """
    curve = _under_illuminant(swatch.bands)
    weight = sum(curve)
    if weight <= 0.0:
        weight = 1.0
    curve = _smooth([reading / weight for reading in curve])
    buckets = tuple(int(reading * 10000.0) // BUCKET_WIDTH for reading in curve)
    return (buckets, swatch.gloss // GLOSS_STEP)


def signature_table(swatches):
    """Signature of every swatch in ``swatches``, keyed by code."""
    return {swatch.code: spectral_signature(swatch) for swatch in swatches}
