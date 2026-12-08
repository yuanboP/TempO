
"""Working with the declared column sequence."""

from .sheet import UnknownColumn


def column_at(sheet, heading):
    """The first column declared under a heading."""
    for column in sheet.order():
        if column.heading == heading:
            return column
    raise UnknownColumn(heading)


def columns_left_of(sheet, heading):
    """The columns declared before this one, in declared order."""
    out = []
    for column in sheet.order():
        if column.heading == heading:
            return out
        out.append(column)
    raise UnknownColumn(heading)


def width_of(sheet, heading):
    """How wide a column prints."""
    return column_at(sheet, heading).width
