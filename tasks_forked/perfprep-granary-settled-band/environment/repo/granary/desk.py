"""Front-desk helpers: one lot at a time, over the counter."""

from .envelope import lot_band
from .lots import parse_lot


def quote_row(spec, row):
    """Tell a walk-in driver which band their single delivery would land in."""
    lot = parse_lot(row)
    return lot_band(spec, lot)


def would_accept(spec, row, max_moisture=14.5):
    lot = parse_lot(row)
    if lot.moisture > max_moisture:
        return False
    return lot_band(spec, lot) is not None
