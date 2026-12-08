
"""Self-applying reference: appends trip_readout to sonde/decode.py."""

import io
import os

BODY = 'def trip_readout(layout, frames):\n    """``(depth, channel, value)`` for every frame with a stamped trip."""\n    slots = layout.slots\n    codes = layout.codes\n    readout = []\n    for frame in frames:\n        ref = frame.trip\n        if not ref:\n            continue\n        name = ref if ref in slots else codes[ref]\n        readout.append((frame.depth, name, unpack_slot(frame.payload, slots[name])))\n    return readout\n'

path = os.path.join("sonde", "decode.py")
with io.open(path, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def trip_readout(" in source:
    raise SystemExit("trip_readout already present in %s" % path)
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(source.rstrip("\n") + "\n\n" + BODY)
print("patched %s" % path)
