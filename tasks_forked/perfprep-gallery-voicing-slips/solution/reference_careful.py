from pathlib import Path

Path("organloft/slips.py").write_text(
    '''"""Tickets the finishing room hangs on each chest."""

from .pipes import Pipe
from .speech import load_for, speech_pipe
from .walk import enclosure_kind, walk_enclosures


def slip_title(unit):
    return f"{enclosure_kind(unit)} {unit.name}"


def headed_load(unit):
    return slip_title(unit), load_for(unit)


def voicing_slips(loft):
    loads = {}

    def gather(unit):
        if isinstance(unit, Pipe):
            return speech_pipe(unit)
        total = 0.0
        for member in unit.members:
            total += gather(member)
        loads[id(unit)] = total
        return total

    gather(loft)
    slips = []
    for unit in walk_enclosures(loft):
        slips.append((unit.name, loads[id(unit)]))
    return slips
'''
)
