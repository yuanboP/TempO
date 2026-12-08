
"""The intake path."""

from .cart import Cart


def accession(cart, items):
    """Take a delivery onto one cart."""
    return cart.place(items)


def by_section(items):
    """Group items by the section they belong to, in first-seen order."""
    out = {}
    for item in items:
        out.setdefault(item.section, []).append(item)
    return out


def accession_delivery(cart, items):
    """Take a delivery, section by section, one placement each."""
    placed = 0
    for _, group in by_section(items).items():
        placed += cart.place(group)
    return placed
