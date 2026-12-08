import io
import os

PATH = os.path.join("cellar", "reports.py")

ADDITION = '''

def readiness_report(book, bottles, as_of):
    """One row per bottle, in code order, saying how it is drinking."""
    rows = []
    for bottle in sorted(bottles, key=lambda b: b.code):
        profile = book.profile_for(bottle.varietal)
        held = years_stored(bottle, as_of)
        if held < profile.min_years:
            window = "early"
        elif held > profile.max_years:
            window = "past"
        else:
            window = "ready"
        rows.append(
            {
                "code": bottle.code,
                "varietal": bottle.varietal,
                "years_stored": held,
                "window": window,
                "at_peak": held == profile.peak_years,
                "traits": list(profile.traits),
            }
        )
    return rows
'''

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def readiness_report" not in source:
    source = source.rstrip("\n") + "\n" + ADDITION

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched %s" % PATH)
