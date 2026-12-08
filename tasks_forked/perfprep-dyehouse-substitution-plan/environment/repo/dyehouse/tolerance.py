"""How far off a shade is allowed to be before a dyer will not take it."""

BANDS = {
    "poplin": 0.09,
    "twill": 0.11,
    "jersey": 0.07,
}

DEFAULT_BAND = 0.10


def band_for(substrate):
    """The tolerance band that applies on a substrate."""
    return BANDS.get(substrate, DEFAULT_BAND)


def within(candidate, substrate):
    """True when a candidate sits inside the band for a substrate."""
    return candidate is not None and candidate.delta <= band_for(substrate)
