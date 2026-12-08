"""Shared shop fixtures for the test suite."""

from ripstop.catalog import Catalog, Pattern
from ripstop.runs import Order, Run

AWNING = """
# two-panel shop awning
selvage 12
piece panel 620 x 1800 qty 4
piece gusset 180 x 240 qty 6
group shell panel gusset
repeat shell 3
"""

DUFFEL = """
selvage 15
piece body 900 x 1200 qty 2
piece end 300 x 300 qty 4
piece strap 60 x 1400 qty 2
group hardware end strap
repeat hardware 2
"""

TARP = """
selvage 10
piece field 1300 x 2400 qty 1
piece hem 90 x 2400 qty 4
"""


def shop_catalog():
    return Catalog(
        [
            Pattern("AWN", "Shop awning", 1400, AWNING),
            Pattern("DUF", "Kit duffel", 1500, DUFFEL),
            Pattern("TRP", "Yard tarp", 1600, TARP),
        ]
    )


def week_run(orders_per_pattern=4):
    run = Run("W18")
    keys = ["AWN", "DUF", "TRP"]
    n = 0
    for round_no in range(orders_per_pattern):
        for key in keys:
            n += 1
            run.add(Order("O%03d" % n, key, 1 + (round_no % 3)))
    return run
