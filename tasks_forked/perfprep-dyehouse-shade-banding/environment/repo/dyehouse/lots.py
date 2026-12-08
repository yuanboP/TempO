"""Dye lots as they come off the line."""

from collections import namedtuple

from .spectra import WAVELENGTHS

Lot = namedtuple("Lot", "lot_id reflectance")


def flat_lot(lot_id, level):
    """Return a lot whose reflectance is *level* at every wavelength."""
    return Lot(lot_id, tuple(float(level) for _ in WAVELENGTHS))


def check(lot):
    """Raise if *lot* does not carry a full reflectance curve."""
    if len(lot.reflectance) != len(WAVELENGTHS):
        raise ValueError("lot %s has %d points, expected %d"
                         % (lot.lot_id, len(lot.reflectance), len(WAVELENGTHS)))
    return lot
