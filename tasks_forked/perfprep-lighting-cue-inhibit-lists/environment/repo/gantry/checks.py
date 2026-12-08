"""Pre-show checks over a cue stack."""

from . import naming
from .cues import parse_cue


def unpatched_designations(book, document):
    """Designations a cue document names that the book has no fixture for."""
    cue = parse_cue(document)
    missing = []
    for designation in cue.levels:
        if book.slot_of(naming.normalize(designation)) is None:
            missing.append(designation)
    return missing


def dark_slots(book, state):
    """Designations of every fixture sitting at zero."""
    dark = []
    for slot, level in enumerate(state):
        if level == 0:
            dark.append(book.designation_of(slot))
    return dark
