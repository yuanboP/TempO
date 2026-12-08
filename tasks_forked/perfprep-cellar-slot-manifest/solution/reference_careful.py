ADDITION = '''

def slot_manifest(bottles):
    """Every bottle in shelving order, one line each."""
    index = build_index(bottles)
    lines = []
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        if bottle.vintage is None:
            year = "----"
        else:
            year = str(bottle.vintage)
        lines.append("%s  %s  %s" % (slot_of(bottle), label, year))
    return lines
'''

import io
import os

TARGET = os.path.join("cellar", "reports.py")

with io.open(TARGET, encoding="utf-8") as fh:
    source = fh.read()

assert "def slot_manifest" not in source, "already applied"

with io.open(TARGET, "a", encoding="utf-8") as fh:
    fh.write(ADDITION)

print("applied ->", TARGET)
