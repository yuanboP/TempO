"""House calibration.

Run once when the shade room opens for the day: a reference lot is read on a
tray straight off the forge so the day's readings can be checked against it.
"""

from . import blending
from .orders import Lot

REFERENCE_LOT = Lot("REF-000", "madder", 10.0, 3)


def house_reference(waters=None):
    """The reference density ladder for the day."""
    waters = blending.WATER_STEPS if waters is None else tuple(waters)
    tray = blending.tray_for(len(waters))
    return blending.ramp_density(tray, REFERENCE_LOT, waters)


def drift(observed, waters=None):
    """How far `observed` sits from the house reference, step for step."""
    reference = house_reference(waters)
    if len(observed) != len(reference):
        raise ValueError("ladder length mismatch")
    return tuple(round(o - r, 6) for o, r in zip(observed, reference))
