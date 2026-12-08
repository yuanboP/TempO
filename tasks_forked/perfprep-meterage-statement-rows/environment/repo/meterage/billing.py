"""Billing runs over a period of readings."""

from .cabinet import open_cabinet


def bill_accounts(readings):
    """Total charge in cents per account."""
    cabinet = open_cabinet()
    totals = {}
    for reading in readings:
        table = cabinet.compiled(reading.plan_id)
        totals[reading.account] = totals.get(reading.account, 0) + table.charge(reading.kwh)
    return totals


def band_census(readings):
    """How many readings landed in each band name."""
    cabinet = open_cabinet()
    census = {}
    for reading in readings:
        name = cabinet.compiled(reading.plan_id).band_for(reading.kwh)
        census[name] = census.get(name, 0) + 1
    return census


def plan_split(readings):
    """Total charge in cents per plan id."""
    cabinet = open_cabinet()
    split = {}
    for reading in readings:
        charge = cabinet.compiled(reading.plan_id).charge(reading.kwh)
        split[reading.plan_id] = split.get(reading.plan_id, 0) + charge
    return split
