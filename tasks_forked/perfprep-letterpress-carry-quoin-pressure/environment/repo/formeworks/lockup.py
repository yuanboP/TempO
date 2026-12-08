"""Quoin work: reading and adjusting the lockup of a single sort."""

from .keys import fold, same_key

DEFAULT_PRESSURE = 0.35

SLACK = 0.02
CRUSH = 0.95


def label(sort):
    """The name a sort is called out by in a lockup note."""
    return fold(sort.key).replace("/", " ")


def sort_for(chase, key):
    """The sort in `chase` named by `key`, or None."""
    for sort in chase.sorts:
        if same_key(sort.key, key):
            return sort
    return None


def pressure_at(chase, key):
    sort = sort_for(chase, key)
    if sort is None:
        return DEFAULT_PRESSURE
    return sort.pressure


def tighten(chase, key, delta):
    sort = sort_for(chase, key)
    if sort is None:
        raise KeyError(key)
    sort.pressure = min(CRUSH, max(SLACK, sort.pressure + delta))
    return sort.pressure


def unlock(chase, key):
    sort = sort_for(chase, key)
    if sort is None:
        raise KeyError("no sort called %s in %s" % (key, chase.name))
    chase.drop(sort)
    return sort


def slack_notes(chase):
    """Lockup notes for every sort dialled below the working minimum."""
    notes = []
    for sort in chase.sorts:
        if sort.pressure < DEFAULT_PRESSURE:
            notes.append("%s is slack at %.2f" % (label(sort), sort.pressure))
    return notes
