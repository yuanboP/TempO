"""Operator-facing helpers over a patched rig."""

from . import naming
from .patch import PatchBook
from .targets import resolve_target


def load(rig):
    """Patch a rig for playback."""
    return PatchBook(rig)


def inspect(book, token, state):
    """Report on the single token an operator typed at the console."""
    slot = resolve_target(book.rig, token)
    if slot is None:
        return None
    return {
        "designation": book.designation_of(slot),
        "level": state[slot],
        "where": naming.describe(book.rig.fixtures[slot]),
    }


def level_sheet(book, state, designations):
    """Level readings for a run of designations, skipping anything unpatched."""
    rows = []
    for designation in designations:
        slot = book.slot_of(naming.normalize(designation))
        if slot is None:
            continue
        rows.append((designation, state[slot]))
    return rows


def highest(book, state, count=3):
    """The count brightest fixtures, brightest first."""
    ranked = sorted(range(len(state)), key=lambda slot: -state[slot])
    return [(book.designation_of(slot), state[slot]) for slot in ranked[:count]]
