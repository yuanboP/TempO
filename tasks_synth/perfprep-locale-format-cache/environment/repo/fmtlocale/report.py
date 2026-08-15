
"""Report text."""

from .api import format_value


def total_line(locale, value):
    """The bottom line of a report."""
    return "total: " + format_value(locale, "currency", value)

def share_line(locale, value):
    """A percentage line."""
    return "share: " + format_value(locale, "percent", value)


def size_line(locale, value):
    """A size line."""
    return "size: " + format_value(locale, "bytes", value)
