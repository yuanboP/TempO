"""The standing weekly run used by the shop floor and the test suite."""

from .recipes import Lot, default_catalog

FABRICS = ("cotton", "silk", "linen", "viscose")
RECIPE_ROTATION = ("R-100", "R-140", "R-205", "R-260", "R-311", "R-380")


def weekly_lots(count=48):
    lots = []
    for i in range(count):
        recipe_id = RECIPE_ROTATION[i % len(RECIPE_ROTATION)]
        lots.append(
            Lot(
                lot_id="L-{:04d}".format(4100 + i * 3),
                recipe_id=recipe_id,
                metres=180 + (i * 37) % 940,
                tint_offset=(i * 5) % 9 - 4,
                fabric=FABRICS[i % len(FABRICS)],
            )
        )
    return lots


def weekly_catalog():
    return default_catalog()
