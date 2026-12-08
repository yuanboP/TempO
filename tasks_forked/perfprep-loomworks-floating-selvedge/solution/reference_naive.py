import io, os

PATH = os.path.join("loomworks", "weave.py")

ADDITION = '''

def weave_selvedged(draft):
    "One row per pick, with a floating selvedge end at each edge."
    rows = []
    for index in range(draft.picks()):
        edged = draft.with_floating_selvedge(index % 2 == 0)
        rows.append(pick_row(edged, index))
    return rows
'''

with io.open(PATH, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def weave_selvedged" not in source:
    with io.open(PATH, "a", encoding="utf-8") as fh:
        fh.write(ADDITION)
print("applied naive ->", PATH)
