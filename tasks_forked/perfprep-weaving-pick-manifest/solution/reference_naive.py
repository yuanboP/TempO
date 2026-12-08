"""Apply the plain implementation of pick_manifest."""

PATH = "loomworks/report.py"

IMPORT = "from .compile import build_plan"
EXTRA = "from .probe import float_row, lift_row, selvage_row, shed_row"

BODY = """

def pick_manifest(draft):
    \"\"\"Every pick of *draft*, laid out in weaving order.\"\"\"
    manifest = []
    for pick in range(draft.pick_count):
        manifest.append({
            "pick": pick,
            "shafts": lift_row(draft, pick),
            "warp_up": sum(1 for up in shed_row(draft, pick) if up),
            "float": float_row(draft, pick),
            "selvage": selvage_row(draft, pick),
            "weft": draft.weft_color(pick),
        })
    return manifest
"""

with open(PATH) as handle:
    source = handle.read()
if EXTRA not in source:
    source = source.replace(IMPORT, IMPORT + "\n" + EXTRA, 1)
if "def pick_manifest(" not in source:
    source = source.rstrip("\n") + "\n" + BODY
with open(PATH, "w") as handle:
    handle.write(source)
print("applied naive pick_manifest")
