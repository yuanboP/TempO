
"""Dockets: what a hide is scheduled for."""

from .yard import NoVat


def vat_for(yard, hide):
    """The vat one hide goes to."""
    return yard.resolve(hide["mark"])


def docket(yard, hide):
    """One docket line for a hide."""
    return (hide["id"], vat_for(yard, hide).name)


def unplaceable(yard, hides):
    """Which hides no vat takes, in the order given."""
    out = []
    for hide in hides:
        try:
            vat_for(yard, hide)
        except NoVat:
            out.append(hide["id"])
    return out
