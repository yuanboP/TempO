ADDITION = '''

def slot_manifest(bottles):
    """Every bottle in shelving order, one line each."""
    lines = []
    for bottle in bottles:
        label = appellation_of(bottle)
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

source = source.replace(
    "from .appellation import build_index",
    "from .appellation import appellation_of, build_index",
)

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(source + ADDITION)

print("applied ->", TARGET)
