
"""The delivery path."""

from .bag import NoSuchLabel


def destinations(bag, label):
    """Where everything under a label is going, in arrival order."""
    return [i.destination for i in bag.under(label)]


def weight_under(bag, label):
    """What a label's items weigh altogether."""
    return sum(i.weight for i in bag.under(label))


def round_sheet(bag, labels):
    """A delivery sheet: the weight behind each label the bag carries."""
    out = {}
    for label in labels:
        if bag.carries(label) and label not in out:
            out[label] = sum(i.weight for i in bag.under(label))
    return out
