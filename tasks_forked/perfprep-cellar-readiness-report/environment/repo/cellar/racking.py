"""Deciding which zone a bottle belongs in."""

from .inventory import years_stored

COOL_FAMILIES = ("still-white", "sparkling")


def zone_for(book, varietal):
    """The zone this cellar shelves *varietal* in."""
    profile = book.profile_for(varietal)
    if profile.family in COOL_FAMILIES:
        return "cool"
    return "deep"


def plan_racking(book, bottles, as_of):
    """Where each bottle should sit, keyed by zone and sorted by code."""
    plan = {zone: [] for zone in book.zones}
    for bottle in sorted(bottles, key=lambda b: b.code):
        zone = zone_for(book, bottle.varietal)
        plan.setdefault(zone, []).append(bottle.code)
    return plan


def misracked(book, bottles):
    """Codes of bottles sitting somewhere other than their zone."""
    wrong = []
    for bottle in sorted(bottles, key=lambda b: b.code):
        if bottle.zone != zone_for(book, bottle.varietal):
            wrong.append(bottle.code)
    return wrong


def crowding(book, bottles, as_of):
    """Zone fill as a fraction of capacity, after racking."""
    plan = plan_racking(book, bottles, as_of)
    out = {}
    for zone, codes in plan.items():
        capacity = book.capacity(zone) or 1
        out[zone] = round(len(codes) / capacity, 3)
    return out


def settling_years(book, bottle, as_of):
    """Years a bottle still owes before it is worth opening."""
    profile = book.profile_for(bottle.varietal)
    return max(0, profile.min_years - years_stored(bottle, as_of))
