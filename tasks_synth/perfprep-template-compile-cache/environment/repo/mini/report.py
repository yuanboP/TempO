
"""Assembling documents out of rendered pieces."""

from .engine import render


def heading(source, context):
    """One rendered heading."""
    return render(source, context).strip()


def joined(source, context, times):
    """One template rendered repeatedly into a single string."""
    return "".join(render(source, context) for _ in range(times))


def document(title_source, body, context):
    """A title above a body."""
    return heading(title_source, context) + "\n" + body


def row_line(source, row):
    """One rendered row of a table."""
    return render(source, row)
