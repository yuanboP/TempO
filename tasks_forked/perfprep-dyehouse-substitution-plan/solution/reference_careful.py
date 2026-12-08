import os

PATH = os.path.join("dyehouse", "api.py")

BLOCK = """

def substitution_plan(book, lots, limit=3):
    "Nearest recipe plus in-band alternates for every lot in a run."
    gamut = compile_gamut(book)
    entries = []
    unmatched = []
    for lot in lots:
        ranked = rank_shades(gamut, lot)
        band = band_for(lot.substrate)
        if not ranked:
            entries.append(
                {
                    "lot": lot.code,
                    "primary": None,
                    "strength": None,
                    "delta": None,
                    "alternates": [],
                }
            )
            unmatched.append(lot.code)
            continue
        head = ranked[0]
        alternates = [c.recipe for c in ranked[1:] if c.delta <= band][:limit]
        entries.append(
            {
                "lot": lot.code,
                "primary": head.recipe,
                "strength": round(head.strength, 4),
                "delta": round(head.delta, 4),
                "alternates": alternates,
            }
        )
    return {"entries": entries, "unmatched": unmatched}
"""

with open(PATH) as handle:
    source = handle.read()
if "def substitution_plan(" not in source:
    source = source.rstrip("\n") + "\n" + BLOCK
with open(PATH, "w") as handle:
    handle.write(source)
print("applied careful implementation to " + PATH)
