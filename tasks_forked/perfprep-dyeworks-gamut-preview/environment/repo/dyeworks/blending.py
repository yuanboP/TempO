"""Shade room arithmetic.

Densities are read off a tray: the calibration curve stamped on the tray is
what turns a pigment's book value into a number the dyer can trust.
"""

from . import trays
from .pigments import pigment

WATER_STEPS = tuple(round(0.05 * i, 2) for i in range(1, 13))


def tray_for(span):
    """Return a tray with room for `span` readings."""
    return trays.forge_tray(span)


def ramp_density(tray, lot, waters):
    """Write the density of `lot` at each water ratio into `tray`, and read it back."""
    book = pigment(lot.pigment_name)
    curve = tray.curve
    width = len(curve)
    slots = tray.slots
    for i, water in enumerate(waters):
        weight = curve[(lot.seed + i * 17) % width]
        slots[i] = (book.base * lot.kilos) / (1.0 + book.absorb * water) * weight
    return tuple(round(slots[i], 6) for i in range(len(waters)))


def blend_lot(lot, water):
    """Density of a single lot at one water ratio."""
    with trays.SCRATCH.borrow(1) as tray:
        return ramp_density(tray, lot, (water,))[0]


def settle_run(order):
    """Mean density across the standard water ladder, one row per lot."""
    rows = []
    with trays.SCRATCH.borrow(len(WATER_STEPS)) as tray:
        for lot in order.lots:
            steps = ramp_density(tray, lot, WATER_STEPS)
            rows.append((lot.lot_id, round(sum(steps) / len(steps), 6)))
    return rows


def rebalance(order, target):
    """Water ratio per lot whose density sits closest to `target`."""
    picks = []
    with trays.SCRATCH.borrow(len(WATER_STEPS)) as tray:
        for lot in order.lots:
            steps = ramp_density(tray, lot, WATER_STEPS)
            best = min(range(len(steps)), key=lambda i: abs(steps[i] - target))
            picks.append((lot.lot_id, WATER_STEPS[best], steps[best]))
    return picks


def spread_of(order):
    """Difference between the strongest and weakest settled lot in an order."""
    rows = settle_run(order)
    if not rows:
        return 0.0
    values = [value for _, value in rows]
    return round(max(values) - min(values), 6)
