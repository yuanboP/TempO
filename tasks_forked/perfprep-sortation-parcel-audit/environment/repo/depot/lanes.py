"""Lane assignment over batches of parcels."""

from collections import Counter, defaultdict

from .profiles import ruleset_for


def assign_lane(ruleset, parcel):
    """Resolve one parcel against an already-resolved rule set."""
    return ruleset.matcher()(parcel)


def sort_batch(yard, parcels):
    """Group parcel tags by the lane they belong in."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    out = defaultdict(list)
    for parcel in parcels:
        lane, _ = assign_lane(books[parcel.service_class], parcel)
        out[lane].append(parcel.tag)
    return {lane: tags for lane, tags in sorted(out.items())}


def lane_loads(yard, parcels):
    """Total grammage heading down each lane."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    loads = Counter()
    for parcel in parcels:
        lane, _ = assign_lane(books[parcel.service_class], parcel)
        loads[lane] += parcel.weight_g
    return loads


def spill_tags(yard, parcels):
    """Tags of parcels no rule claimed."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    tags = []
    for parcel in parcels:
        _, rule = assign_lane(books[parcel.service_class], parcel)
        if rule is None:
            tags.append(parcel.tag)
    return tags
