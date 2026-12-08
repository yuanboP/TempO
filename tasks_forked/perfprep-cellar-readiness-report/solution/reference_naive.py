import io
import os

PATH = os.path.join("cellar", "reports.py")

IMPORT = "from .summary import describe_varietal, readiness_of\n"

ADDITION = '''

def readiness_report(book, bottles, as_of):
    """One row per bottle, in code order, saying how it is drinking."""
    rows = []
    for bottle in sorted(bottles, key=lambda b: b.code):
        spec = describe_varietal(bottle.varietal)
        held = years_stored(bottle, as_of)
        rows.append(
            {
                "code": bottle.code,
                "varietal": bottle.varietal,
                "years_stored": held,
                "window": readiness_of(bottle.varietal, held),
                "at_peak": held == spec["peak_years"],
                "traits": list(spec["traits"]),
            }
        )
    return rows
'''

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if IMPORT not in source:
    source = source.replace(
        "from .racking import zone_for\n",
        "from .racking import zone_for\n" + IMPORT,
        1,
    )
if "def readiness_report" not in source:
    source = source.rstrip("\n") + "\n" + ADDITION

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched %s" % PATH)
