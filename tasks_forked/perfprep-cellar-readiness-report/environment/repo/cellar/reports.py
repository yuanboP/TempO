"""Reports the cellar keeper runs over the whole book."""

from .inventory import years_stored
from .racking import zone_for


def drinking_window_report(book, bottles, as_of):
    """First and last good year for every varietal held, sorted by varietal."""
    rows = []
    for varietal in sorted({bottle.varietal for bottle in bottles}):
        profile = book.profile_for(varietal)
        oldest = min(b.vintage for b in bottles if b.varietal == varietal)
        rows.append(
            {
                "varietal": varietal,
                "opens": oldest + profile.min_years,
                "closes": oldest + profile.max_years,
            }
        )
    return rows


def slipping_soon(book, bottles, as_of, horizon=2):
    """Codes of bottles that go past their window within *horizon* years."""
    codes = []
    for bottle in sorted(bottles, key=lambda b: b.code):
        profile = book.profile_for(bottle.varietal)
        held = years_stored(bottle, as_of)
        if profile.max_years - held <= horizon:
            codes.append(bottle.code)
    return codes


def restock_report(book, bottles, as_of):
    """Varietals held with nothing currently inside its drinking window."""
    holdings = {}
    for bottle in bottles:
        holdings.setdefault(bottle.varietal, []).append(bottle)

    thin = []
    for varietal in sorted(holdings):
        profile = book.profile_for(varietal)
        drinkable = [
            bottle
            for bottle in holdings[varietal]
            if profile.min_years <= years_stored(bottle, as_of) <= profile.max_years
        ]
        if not drinkable:
            thin.append(varietal)
    return thin


def zone_pressure(book, bottles, as_of):
    """How many bottles each zone is being asked to take."""
    pressure = {}
    for bottle in bottles:
        zone = zone_for(book, bottle.varietal)
        pressure[zone] = pressure.get(zone, 0) + 1
    return pressure
