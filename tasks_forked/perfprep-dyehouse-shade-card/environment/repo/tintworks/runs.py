"""Production runs: what the floor actually dyes on a given day."""

from . import mixing, pigments


def dispatch(pool, orders):
    """Reading per order. `orders` are (order_id, recipe, litres) triples."""
    sheet = {}
    with pool.checkout() as vessel:
        for order_id, recipe, litres in orders:
            vessel.reset()
            sheet[order_id] = mixing.charge_all(vessel, mixing.dilute(recipe, litres))
    return sheet


def rework(pool, recipe, attempts):
    """Readings from re-running `recipe` at rising strength until it takes."""
    readings = []
    with pool.checkout() as vessel:
        for n in range(1, attempts + 1):
            vessel.reset()
            readings.append(mixing.charge_all(vessel, recipe.scaled(n)))
    return readings


def consumption(orders):
    """Grams of each pigment the day's orders will draw from the store."""
    totals = {}
    for _, recipe, litres in orders:
        for pigment, grams in recipe.parts:
            pigments.strength(pigment)
            totals[pigment] = totals.get(pigment, 0) + grams * litres
    return totals
