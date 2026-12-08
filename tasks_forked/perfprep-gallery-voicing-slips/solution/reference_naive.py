from pathlib import Path

Path("organloft/slips.py").write_text(
    '''"""Tickets the finishing room hangs on each chest."""

from .speech import load_for
from .walk import enclosure_kind, walk_enclosures


def slip_title(unit):
    return f"{enclosure_kind(unit)} {unit.name}"


def headed_load(unit):
    return slip_title(unit), load_for(unit)


def voicing_slips(loft):
    return [(unit.name, load_for(unit)) for unit in walk_enclosures(loft)]
'''
)
