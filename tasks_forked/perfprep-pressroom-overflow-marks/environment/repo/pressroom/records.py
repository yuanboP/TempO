"""Copy records queued for imposition."""

from . import stocks


class Record(object):
    __slots__ = ("record_id", "lines", "stock")

    def __init__(self, record_id, lines, stock="book"):
        if stock not in stocks.ADJUSTMENTS:
            raise ValueError("unknown stock %r" % (stock,))
        self.record_id = record_id
        self.lines = list(lines)
        self.stock = stock

    def __repr__(self):
        return "Record(%r, %d lines, %r)" % (self.record_id, len(self.lines), self.stock)


def parse_manifest(rows):
    out = []
    for row in rows:
        out.append(Record(row["id"], row.get("lines", ()), row.get("stock", "book")))
    return out


def stocks_used(records):
    return sorted({record.stock for record in records})
