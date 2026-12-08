"""Periodic lock surveys of a sealed vault quarter."""

from excise.desk import ExciseDesk


def lock_survey(bond):
    desk = ExciseDesk.bind(bond)
    return desk.survey()


def same_lock(left, right):
    """True when two bonds still carry the same dip mark."""
    desk_left = ExciseDesk.bind(left)
    desk_right = ExciseDesk.bind(right)
    return desk_left.dip == desk_right.dip
