"""Stock drafts kept on the mill's sample pegs."""

TABBY = """
TITLE tabby
ENDS 8
SHAFTS 2
THREADING 4(1 2)
TIEUP 1:1 2:2
TREADLING 4(1 2)
WARP 4(cream navy)
"""

HERRINGBONE = """
TITLE herringbone
SHAFTS 4
THREADING 1 2 3 4 4 3 2 1
TIEUP 1:1,2 2:2,3 3:3,4 4:1,4
TREADLING 1 2 3 4 3 2
WARP cream cream tan tan tan tan cream cream
"""

BROKEN_TWILL = """
TITLE broken-twill
SHAFTS 4
THREADING 2(1 2 3 4)
TIEUP 1:1,2 2:2,3 3:3,4 4:4,1
TREADLING 2(1 2 3 4)
WARP 8(gold)
"""

POINT_TWILL = """
TITLE point
SHAFTS 4
THREADING 1 2 3 4 3 2
TIEUP 1:1,4 2:1,2 3:2,3 4:3,4
TREADLING 1 2 3 4 3 2
WARP madder tan tan madder tan tan
"""

STOCK = {
    "tabby": TABBY,
    "herringbone": HERRINGBONE,
    "broken-twill": BROKEN_TWILL,
    "point": POINT_TWILL,
}


def stock_names() -> tuple[str, ...]:
    return tuple(STOCK)
