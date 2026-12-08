"""Reports printed for the reading room and the conservation lab."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ShelfRow:
    reel: str
    refs: int


@dataclass(frozen=True)
class ShelfReport:
    collection: str
    rows: tuple
    total: int


def shelf_report(catalog, collection):
    """How the exposures in COLLECTION are spread across the shelf."""
    counts = {}
    for ref in catalog.refs_in(collection):
        record = catalog.record(ref)
        counts[record.reel] = counts.get(record.reel, 0) + 1
    rows = tuple(ShelfRow(reel=reel, refs=n) for reel, n in sorted(counts.items()))
    return ShelfReport(
        collection=collection,
        rows=rows,
        total=sum(row.refs for row in rows),
    )


def shelf_lines(report):
    """Render a shelf report as plain text."""
    lines = ["%s (%d)" % (report.collection, report.total)]
    for row in report.rows:
        lines.append("  %-6s %d" % (row.reel, row.refs))
    return "\n".join(lines)
