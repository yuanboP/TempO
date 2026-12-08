
"""The quoting desk."""

from .table import Table


def fresh_table(source):
    """A table holding what the source says right now."""
    return Table(source)


def snapshot(source):
    """The rates the source says right now, whatever any table holds."""
    return dict(source.read())


def moved(table):
    """Whether the source has moved since the table last looked."""
    return table.source.stamp() != table.stamp
