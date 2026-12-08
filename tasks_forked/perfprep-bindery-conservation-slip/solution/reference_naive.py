"""Apply the naive reference implementation of conservation_slip."""

import io
import os

TARGET = os.path.join("bindery", "reports.py")

ADDITION = '''

def conservation_slip(press, volume):
    """Damaged leaves of a volume, gathered by signature."""
    press.open(volume)
    slips = []
    for gathering in volume.gatherings:
        flagged = []
        for leaf in gathering.leaves:
            if leaf.condition == "sound":
                continue
            flagged.append(
                {
                    "leaf": leaf.leaf_id,
                    "folio": lookup.position_of(volume, leaf.leaf_id),
                    "condition": leaf.condition,
                }
            )
        if not flagged:
            continue
        flagged.sort(key=lambda row: row["folio"])
        slips.append({"signature": gathering.signature, "flagged": flagged})
    return slips
'''

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def conservation_slip" not in source:
    source = source.replace(
        "from . import collation",
        "from . import collation\nfrom . import lookup",
        1,
    )
    source = source.rstrip("\n") + "\n" + ADDITION.lstrip("\n")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)

print("naive reference applied to %s" % TARGET)
