"""Tickets the finishing room hangs on each chest."""

from .speech import load_for
from .walk import enclosure_kind


def slip_title(unit):
    return f"{enclosure_kind(unit)} {unit.name}"


def headed_load(unit):
    return slip_title(unit), load_for(unit)
