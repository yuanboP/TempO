
"""The quoting path."""

from .source import UnknownBand


def quote(table, order):
    """What one order costs."""
    return round(table.rate(order["band"]) * order["weight"], 2)


def book(table, orders):
    """Quote a book of orders against one refresh."""
    table.refresh()
    out = []
    for order in orders:
        try:
            out.append(quote(table, order))
        except UnknownBand:
            out.append(None)
    return out


def total(table, orders):
    """What a book of orders costs altogether."""
    return round(sum(v for v in book(table, orders) if v is not None), 2)
