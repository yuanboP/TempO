"""Severity vocabulary shared by every part of the grader."""

BAND_ORDER = ("clear", "advisory", "action", "critical")


def severity(band):
    """Rank a band. Bands outside the vocabulary rank below everything."""
    if band in BAND_ORDER:
        return BAND_ORDER.index(band)
    return -1


def highest(bands):
    """Return the most severe band in an iterable, or "clear" if it is empty."""
    best = "clear"
    for band in bands:
        if severity(band) > severity(best):
            best = band
    return best
