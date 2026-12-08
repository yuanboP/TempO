
"""Planning shelving trips."""


def shelve(cart, item):
    """Put one item on a cart."""
    return cart.admit(item)


def trip_height(items):
    """How tall a trip's stack is."""
    return sum(item.height for item in items)


def sections_touched(items):
    """Which sections a trip visits, in first-seen order."""
    seen = []
    for item in items:
        if item.section not in seen:
            seen.append(item.section)
    return seen
