
"""Rendering rows against a sheet."""

from .sheet import UnknownColumn


def value(sheet, row, heading):
    """One cell, cast to the column's kind."""
    return sheet.column(heading).cast(row.get(heading))


def render(sheet, row, headings):
    """A rendered row: one cast cell per heading the sheet declares."""
    out = {}
    for heading in headings:
        if sheet.declares(heading) and heading not in out:
            out[heading] = sheet.column(heading).cast(row.get(heading))
    return out


def required_missing(sheet, row):
    """Which required columns a row leaves empty, in declared order."""
    return [c.heading for c in sheet.order() if c.required and row.get(c.heading) is None]
