"""Intake desk: what the mixing bench sends up against the shade book."""

from .compare import matches
from .normalize import signature_table


def confirm_replacement(recorded, proposed):
    """True when a proposed swatch may stand in for a recorded one."""
    return matches(recorded, proposed)


def partition_batch(book, batch):
    """Split ``batch`` codes into those the book already holds and the rest."""
    shelved = set(signature_table(book).values())
    table = signature_table(batch)
    known = []
    fresh = []
    for swatch in batch:
        if table[swatch.code] in shelved:
            known.append(swatch.code)
        else:
            fresh.append(swatch.code)
    return known, fresh


def batch_shades(batch):
    """The distinct signatures carried by an incoming batch."""
    return set(signature_table(batch).values())
