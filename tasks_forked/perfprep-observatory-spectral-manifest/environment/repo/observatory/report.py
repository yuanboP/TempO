"""Listings printed for the night operator."""


def airmass_table(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    rows = []
    for exposure in plan.exposures:
        record = records[exposure.designation]
        rows.append((exposure.label, record["designation"], record["magnitude"]))
    return rows


def constellation_spread(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    spread = {}
    for exposure in plan.exposures:
        record = records[exposure.designation]
        spread.setdefault(record["constellation"], []).append(exposure.label)
    for labels in spread.values():
        labels.sort()
    return spread


def filter_totals(plan):
    totals = {}
    for exposure in plan.exposures:
        totals[exposure.filter_name] = totals.get(exposure.filter_name, 0) + exposure.seconds
    return totals


def brightest_first(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    ordered = sorted(
        plan.exposures,
        key=lambda exposure: (records[exposure.designation]["magnitude"], exposure.slot),
    )
    return [exposure.label for exposure in ordered]
