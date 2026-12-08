"""Lot reports for the dyehouse floor."""

from . import blending, vats


def strength_table(lot):
    """Return [(code, shade)] in card order."""
    rows = []
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            rows.append((recipe.code, round(vat.reading(), 6)))
    return rows


def channel_load(lot):
    """Return [(code, dominant channel, shade)] in card order."""
    rows = []
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            rows.append((recipe.code, recipe.dominant(), round(vat.reading(), 6)))
    return rows


def heaviest(lot, count=3):
    """Return the codes of the deepest shades in the lot."""
    table = strength_table(lot)
    table.sort(key=lambda row: (-row[1], row[0]))
    return [row[0] for row in table[:count]]
