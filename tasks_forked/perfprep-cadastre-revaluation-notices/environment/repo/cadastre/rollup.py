"""Band totals for the rating report."""

from .parcels import by_pid


def band_counts(roll):
    index = roll.index()
    return {label: len(members) for label, members in index.groups().items()}


def band_totals(roll):
    index = roll.index()
    lookup = by_pid(roll.parcels)
    totals = {}
    for label, members in index.groups().items():
        totals[label] = sum(lookup[pid].assessed_value for pid in members)
    return totals


def largest_band(roll):
    counts = band_counts(roll)
    return max(sorted(counts), key=lambda label: counts[label])
