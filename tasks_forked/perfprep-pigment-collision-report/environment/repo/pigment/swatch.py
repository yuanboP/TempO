"""Swatch records handled by the matching bench."""

from dataclasses import dataclass

BAND_COUNT = 12


@dataclass(frozen=True)
class Swatch:
    """A measured pigment sample.

    ``bands`` holds one reflectance reading per spectrometer band and
    ``gloss`` is the sheen reading in tenths of a gloss unit.
    """

    code: str
    name: str
    bands: tuple
    gloss: int = 0

    def __post_init__(self):
        if len(self.bands) != BAND_COUNT:
            raise ValueError("a swatch needs %d band readings" % BAND_COUNT)
        if any(reading < 0 for reading in self.bands):
            raise ValueError("band readings are never negative")


def make_swatch(code, name, bands, gloss=0):
    """Build a swatch, coercing the readings to a tuple of floats."""
    return Swatch(code=code, name=name, bands=tuple(float(b) for b in bands), gloss=int(gloss))
