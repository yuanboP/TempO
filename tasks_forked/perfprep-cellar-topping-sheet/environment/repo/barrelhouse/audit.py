"""Floor-wide totals for the monthly cellar audit."""


def ullage_totals(registry):
    """Total ullage, in millimetres, per rack."""
    manifest = registry.manifest()
    totals = {}
    for record in manifest.records():
        totals[record.rack] = totals.get(record.rack, 0) + record.ullage_mm
    return totals


def rack_counts(registry):
    """How many casks sit in each rack."""
    manifest = registry.manifest()
    counts = {}
    for record in manifest.records():
        counts[record.rack] = counts.get(record.rack, 0) + 1
    return counts
