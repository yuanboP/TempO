import io, os

PATH = os.path.join("dyeworks", "blending.py")

BLOCK = '''

GamutPreview = namedtuple("GamutPreview", "lot_id floor ceiling steps")


def preview_gamut(order):
    """Floor, ceiling and full ladder of every lot in `order`."""
    previews = []
    for lot in order.lots:
        with trays.SCRATCH.borrow(len(WATER_STEPS)) as tray:
            steps = ramp_density(tray, lot, WATER_STEPS)
        previews.append(GamutPreview(lot.lot_id, min(steps), max(steps), steps))
    return previews
'''

with io.open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()

src = src.replace(
    "from . import trays\n",
    "from collections import namedtuple\n\nfrom . import trays\n",
    1,
)

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)

print("applied careful ->", PATH)
