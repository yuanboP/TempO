"""The accession digest circulated after each month closes."""

from .reader import ReelReader


def monthly_digest(catalog, month):
    """One line per exposure accessioned in MONTH, in reference order."""
    reader = ReelReader(catalog)
    lines = []
    for ref in catalog.refs_accessioned(month):
        record = catalog.record(ref)
        frame = reader.read_frame(ref)
        lines.append(
            "%s  %-8s  %-10s  %.2f" % (ref, record.collection, frame.emulsion, frame.density)
        )
    return "\n".join(lines)


def digest_header(catalog, month):
    count = len(catalog.refs_accessioned(month))
    return "accessions for %s: %d exposure(s)" % (month, count)
