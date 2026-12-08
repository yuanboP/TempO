"""Resolve a spindle mark on a lay plan.

    spindle = spindle_named(plan, "H-4")
    spindle.strand.key
"""

from ropewalk.errors import UnknownMark


def spindle_named(plan, mark):
    """Return the spindle whose chalk mark equals *mark*."""
    for spindle in plan.spindles:
        if spindle.mark == mark:
            return spindle
    raise UnknownMark(mark)
