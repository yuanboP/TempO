import io
import re

PATH = "apiary/reconcile.py"

src = io.open(PATH, encoding="utf-8").read()

src = src.replace(
    "from .frames import sort_by_slot",
    "from .frames import DriftEntry, sort_by_slot",
)
assert "DriftEntry" in src

if not re.search(r"^def inspection_drift\(", src, re.M):
    src = src.rstrip("\n") + '''


def inspection_drift(previous, incoming):
    """Describe where each frame on ``incoming`` sat on the previous sheet."""
    before = Placement(previous)
    entries = []
    for frame in incoming:
        prior = before.find(frame.tag)
        if prior is None:
            entries.append(DriftEntry(frame.tag, None, frame.slot, False))
        else:
            entries.append(
                DriftEntry(frame.tag, prior.slot, frame.slot, prior.comb != frame.comb)
            )
    return entries
'''

io.open(PATH, "w", encoding="utf-8").write(src)
print("applied careful ->", PATH)
