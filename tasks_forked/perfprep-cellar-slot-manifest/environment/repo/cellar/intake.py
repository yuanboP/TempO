"""Bench side helpers used when a single bottle is logged in."""

from __future__ import annotations

from .appellation import appellation_of
from .model import parse_row, slot_of


def describe(bottle):
    """One line receipt for a bottle that has just been shelved."""
    year = str(bottle.vintage) if bottle.vintage is not None else "NV"
    return "%s -> %s (%s)" % (slot_of(bottle), appellation_of(bottle), year)


def log_row(row):
    """Parse one import row and hand back the bottle plus its receipt."""
    bottle = parse_row(row)
    return bottle, describe(bottle)
