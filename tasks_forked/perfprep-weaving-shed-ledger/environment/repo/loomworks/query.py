"""Single answers about a draft.

These are the lookups the shell command and the drawdown viewer ask for when a
weaver points at one thing on screen.
"""

from . import shed


def shed_of(draft, pick):
    """The row of the shed for one pick: 1 where an end stands raised."""
    return shed.build_table(draft).row(pick)


def ends_on_shaft(draft, shaft):
    """Warp ends threaded through ``shaft``, ascending."""
    return tuple(end for end, s in enumerate(draft.threading) if s == shaft)


def shafts_of_treadle(draft, treadle):
    """Shafts the given treadle lifts, ascending."""
    return draft.tieup[treadle]
