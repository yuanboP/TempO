"""Bench comparisons between two swatches."""

from .normalize import spectral_signature


def matches(left, right):
    """True when the bench reads both swatches as the same shade."""
    return spectral_signature(left) == spectral_signature(right)


def sheen_gap(left, right):
    """Absolute difference in sheen between two swatches."""
    return abs(left.gloss - right.gloss)
