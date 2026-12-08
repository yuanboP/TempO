
"""Tallying against the arrival sequence."""

from .bag import NoSuchLabel, fold


def first_labelled(bag, label):
    """The first item that arrived under a label."""
    wanted = fold(label)
    for item in bag.order():
        if fold(item.label) == wanted:
            return item
    raise NoSuchLabel(label)


def arrived_before(bag, label):
    """The items that arrived before the first one under this label."""
    wanted = fold(label)
    out = []
    for item in bag.order():
        if fold(item.label) == wanted:
            return out
        out.append(item)
    raise NoSuchLabel(label)


def count_under(bag, label):
    """How many items arrived under a label."""
    wanted = fold(label)
    n = 0
    for item in bag.order():
        if fold(item.label) == wanted:
            n += 1
    if n == 0:
        raise NoSuchLabel(label)
    return n
