"""Small shared helpers for the reports."""


def active(lots):
    """The lots that are not under quarantine, in the order given."""
    return [lot for lot in lots if not lot.quarantined]


def group_by_chamber(lots):
    """Map chamber code -> lots, preserving the order they arrived in."""
    grouped = {}
    for lot in lots:
        grouped.setdefault(lot.chamber, []).append(lot)
    return grouped


def seeds_held(lots):
    """Total seed count over `lots`."""
    return sum(lot.seeds for lot in lots)


def taxa_of(lots):
    """Sorted set of taxon names over `lots`."""
    return sorted({lot.taxon for lot in lots})
