import io
import os

TARGET = os.path.join("stencilworks", "proofs.py")

IMPORTS = (
    "from .raster import coverage_of, rasterize\n"
    "\n"
)

BODY = '''

def proof_sheet(panels):
    rows = []
    for panel in panels:
        marked = rasterize(panel).marked()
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
