
"""The one-shot surface."""

from .patterns import KINDS, compile_pattern


def format_value(locale, kind, value):
    """Format one value."""
    return compile_pattern(locale, kind)(value)


def kinds():
    return list(KINDS)
