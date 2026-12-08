"""Allocating settled lots into bin assignments."""

from .envelope import envelope_for, band_of


def allocate(spec, lots, bin_capacity_kg=20000.0):
    """Group lots by resolved band, splitting each band across bins."""
    envelope = envelope_for(spec)
    buckets = {}
    for lot in lots:
        label = band_of(envelope, lot.screen_grade)
        if label is None:
            continue
        buckets.setdefault(label, []).append(lot)

    plan = []
    for label in sorted(buckets):
        loaded = 0.0
        current = []
        for lot in buckets[label]:
            if current and loaded + lot.mass_kg > bin_capacity_kg:
                plan.append((label, tuple(l.lot_id for l in current)))
                current = []
                loaded = 0.0
            current.append(lot)
            loaded += lot.mass_kg
        if current:
            plan.append((label, tuple(l.lot_id for l in current)))
    return plan


def unmatched(spec, lots):
    envelope = envelope_for(spec)
    return tuple(l.lot_id for l in lots if band_of(envelope, l.screen_grade) is None)
