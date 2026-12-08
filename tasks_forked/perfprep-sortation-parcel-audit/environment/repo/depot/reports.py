"""Paperwork produced for a sorted batch."""

from collections import Counter

from .lanes import assign_lane
from .profiles import ruleset_for


def manifest(yard, parcels):
    """One ``(lane, tag)`` pair per parcel, ordered by lane then tag."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    rows = []
    for parcel in parcels:
        lane, _ = assign_lane(books[parcel.service_class], parcel)
        rows.append((lane, parcel.tag))
    return sorted(rows)


def exception_list(yard, parcels):
    """Tags routed by hand, with the rule that flagged them."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    rows = []
    for parcel in parcels:
        lane, rule = assign_lane(books[parcel.service_class], parcel)
        if lane in ("MANUAL", "VAULT"):
            rows.append((parcel.tag, lane, rule))
    return rows


def rule_usage(yard, parcels):
    """How many parcels each named rule claimed."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    counts = Counter()
    for parcel in parcels:
        _, rule = assign_lane(books[parcel.service_class], parcel)
        counts[rule or "-"] += 1
    return counts
