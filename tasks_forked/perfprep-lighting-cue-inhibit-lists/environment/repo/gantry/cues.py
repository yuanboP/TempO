"""Cue documents and their playback onto a level state."""

from dataclasses import dataclass, field

from . import naming


@dataclass
class Cue:
    ident: str
    levels: dict = field(default_factory=dict)
    fade: float = 3.0


def parse_cue(document):
    """Build a Cue from a plain cue document."""
    return Cue(
        ident=str(document["id"]),
        levels=dict(document.get("levels", {})),
        fade=float(document.get("fade", 3.0)),
    )


def apply_cue(book, cue, state):
    """Return the level state produced by playing cue on top of state."""
    result = list(state)
    for designation, level in cue.levels.items():
        slot = book.slot_of(naming.normalize(designation))
        if slot is None:
            continue
        result[slot] = int(level)
    return result


def play(book, documents, state=None):
    """Play a sequence of cue documents in order and return the final state."""
    current = list(state) if state is not None else book.blank_state()
    for document in documents:
        current = apply_cue(book, parse_cue(document), current)
    return current
