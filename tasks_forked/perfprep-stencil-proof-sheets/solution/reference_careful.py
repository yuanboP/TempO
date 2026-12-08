import io
import os

TARGET = os.path.join("stencilworks", "proofs.py")

IMPORTS = (
    "from .beds import SHOP_POOL\n"
    "from .raster import coverage_of, rasterize_onto\n"
    "\n"
)

BODY = '''

def proof_sheet(panels):
    rows = []
    for panel in panels:
        with SHOP_POOL.borrow(panel.width, panel.height) as bed:
            marked = rasterize_onto(panel, bed)
        rows.append(
            {
                "label": label_for(panel),
                "marked": marked,
                "ratio": coverage_of(marked, panel),
            }
        )
    return rows
'''

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

anchor = "WIDE_PANEL = 40"
source = source.replace(anchor, IMPORTS + anchor, 1)
source = source.rstrip("\n") + "\n" + BODY

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched %s" % TARGET)
