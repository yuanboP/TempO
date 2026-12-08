"""Daily close-out sheet for debris pulled from basins."""

from inletvac.oneshot import clean_inlet


def route_total(records):
    """Sum debris on tickets the field tablet already produced."""
    return round(sum(r.debris_kg for r in records), 3)


def by_ward(records, catalog):
    """Group ticket debris by the inlet's ward."""
    buckets = {}
    for rec in records:
        ward = catalog.get(rec.asset_id).ward
        buckets[ward] = round(buckets.get(ward, 0.0) + rec.debris_kg, 3)
    return buckets


def complaint_total(inlets, operator="desk"):
    """Citizen-complaint inlets, each handled as its own walk-in job."""
    recs = [
        clean_inlet(i, operator=operator, truck="float")
        for i in inlets
    ]
    return round(sum(r.debris_kg for r in recs), 3)


def ticket_count(records):
    return len(records)


def operator_names(records):
    """Unique operator stamps in first-seen order."""
    names = []
    for rec in records:
        if rec.operator and rec.operator not in names:
            names.append(rec.operator)
    return names
