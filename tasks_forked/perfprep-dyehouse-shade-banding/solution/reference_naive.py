"""Apply the naive reference implementation of sort_shades."""

import pathlib

PATH = pathlib.Path("dyehouse/sorting.py")
ANCHOR = "from .lots import Lot"

ADDITION = """

def sort_shades(lots, illuminant, tolerance):
    # Bands are opened in the order the lots are seen.
    bands = []
    anchors = []
    for lot in lots:
        bench = bench_for(illuminant)
        colour = bench.lab(lot.reflectance)
        placed = False
        for index, anchor in enumerate(anchors):
            if bench.delta_e(anchor, colour) <= tolerance:
                bands[index].append(lot.lot_id)
                placed = True
                break
        if not placed:
            anchors.append(colour)
            bands.append([lot.lot_id])
    return bands
"""

source = PATH.read_text()
assert ANCHOR in source, "anchor import missing"
source = source.replace(ANCHOR, ANCHOR + "\nfrom .benches import bench_for", 1)
PATH.write_text(source + ADDITION)
print("applied naive sort_shades")
