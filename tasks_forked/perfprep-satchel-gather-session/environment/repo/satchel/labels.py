
"""Printing parcel labels."""

from .courier import Unavailable


def pull(courier, code):
    """One parcel, by code."""
    return courier.fetch(code)


def label(code, parcel):
    """The label line for one parcel."""
    return f"{code} -> {parcel.get('depot', '?')} ({parcel.get('weight', 0)}g)"


def label_one(courier, code):
    """The label for one parcel, fetched now."""
    return label(code, pull(courier, code))


def missing(courier, codes):
    """The codes no depot holds."""
    return [c for c in codes if not courier.holds(c)]
