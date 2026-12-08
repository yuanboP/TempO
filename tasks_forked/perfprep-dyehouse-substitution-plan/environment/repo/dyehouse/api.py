"""The calls the floor actually makes."""

from .gamut import compile_gamut, rank_shades, best_shade
from .tolerance import band_for, within


def shade_of(book, lot):
    """The nearest recipe for a single lot, or None."""
    return best_shade(compile_gamut(book), lot)


def shortlist_for(book, lot, limit=4):
    """Ranked candidates for a single lot, nearest first."""
    return rank_shades(compile_gamut(book), lot)[:limit]


def shade_table(book, lots):
    """Lot code -> nearest candidate, for a run of lots."""
    gamut = compile_gamut(book)
    return {lot.code: best_shade(gamut, lot) for lot in lots}


def coverage_report(book, lots):
    """Split a run into lots the book covers and lots it does not."""
    gamut = compile_gamut(book)
    inside = []
    outside = []
    for lot in lots:
        candidate = best_shade(gamut, lot)
        if within(candidate, lot.substrate):
            inside.append(lot.code)
        else:
            outside.append(lot.code)
    return {"inside": inside, "outside": outside}


def family_spread(book, lots):
    """How often each recipe family wins across a run."""
    gamut = compile_gamut(book)
    spread = {family: 0 for family in book.families()}
    for lot in lots:
        candidate = best_shade(gamut, lot)
        if candidate is None:
            continue
        recipe = book.get(candidate.recipe)
        if recipe is not None:
            spread[recipe.family] = spread.get(recipe.family, 0) + 1
    return spread


def band_of(lot):
    """The tolerance band a lot is judged against."""
    return band_for(lot.substrate)
