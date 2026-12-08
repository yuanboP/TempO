"""Run planning: the things the floor actually asks for."""

from .bath import DEFAULT_LIQUOR_RATIO
from .recipes import Swatch
from .report import collate
from .shortcuts import dye_one
from .vat import Vat


def run_lot(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Dye a whole lot of swatches and report on it."""
    entries = []
    with Vat(liquor_ratio=liquor_ratio, label="lot") as vat:
        for swatch in swatches:
            entries.append(vat.dye(swatch))
    return collate(entries)


def run_ladder(recipe, depths, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Dye one recipe at a ladder of depths."""
    entries = []
    with Vat(liquor_ratio=liquor_ratio, label="ladder") as vat:
        for step, depth in enumerate(depths, start=1):
            swatch = Swatch("%s-L%d" % (recipe.name, step), recipe, depth)
            entries.append(vat.dye(swatch))
    return collate(entries)


def run_matched_pair(swatch, ratios):
    """Dye the same swatch down a list of liquor ratios."""
    entries = []
    for ratio in ratios:
        with Vat(liquor_ratio=ratio, label="pair") as vat:
            entries.append(vat.dye(swatch))
    return collate(entries)


def restrike(swatch, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Re-dip a swatch that came off the floor off-shade."""
    return dye_one(swatch, liquor_ratio=liquor_ratio)
