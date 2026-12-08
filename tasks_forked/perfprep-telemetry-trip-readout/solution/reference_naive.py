
"""Self-applying reference: appends trip_readout to sonde/decode.py."""

import io
import os

BODY = 'def trip_readout(layout, frames):\n    """``(depth, channel, value)`` for every frame with a stamped trip."""\n    readout = []\n    for frame in frames:\n        ref = frame.trip\n        if not ref:\n            continue\n        name, slot = resolve_channel(layout.channels, ref)\n        readout.append((frame.depth, name, unpack_slot(frame.payload, slot)))\n    return readout\n'

path = os.path.join("sonde", "decode.py")
with io.open(path, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def trip_readout(" in source:
    raise SystemExit("trip_readout already present in %s" % path)
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(source.rstrip("\n") + "\n\n" + BODY)
print("patched %s" % path)
