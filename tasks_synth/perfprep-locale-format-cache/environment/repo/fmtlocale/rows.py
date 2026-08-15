
"""Rendering many rows of one kind."""

from .formatter import Formatter


def format_column(locale, kind, values):
    """Format a column of values of one kind."""
    formatter = Formatter(locale)
    return [formatter.apply(kind, value) for value in values]


def format_pairs(locale, pairs):
    """Format (kind, value) pairs for one locale."""
    formatter = Formatter(locale)
    return [formatter.apply(kind, value) for kind, value in pairs]
