"""Reporting bands for each banded analyte."""

_BANDS = {
    "alt": (12.0, 48.0),
    "crp": (1.0, 8.0),
    "tsh": (0.4, 4.0),
    "k": (3.5, 5.2),
}

UNBANDED = "unbanded"


def banded_analytes():
    """Analytes that carry a reporting band."""
    return sorted(_BANDS)


def limits(analyte):
    """The (low, high) cut points for one analyte, or None."""
    pair = _BANDS.get(analyte)
    return None if pair is None else tuple(pair)


def band_for(analyte, value):
    """Place a concentration into its reporting band."""
    pair = _BANDS.get(analyte)
    if pair is None:
        return UNBANDED
    low, high = pair
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "normal"
