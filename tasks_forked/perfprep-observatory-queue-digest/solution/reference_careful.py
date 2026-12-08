"""Careful reference: one registry serves the whole queue."""

IMPORT_OLD = 'from .registry import ProfileRegistry'
IMPORT_NEW = 'from .registry import ProfileRegistry'
BODY = 'def queue_digest(queue):\n    """A verdict row for every observation in the queue."""\n    rows = []\n    registry = ProfileRegistry()\n    for obs in queue:\n        profile = registry.profile(obs.instrument)\n        band = profile["bands"].get(obs.band)\n        if band is None:\n            rows.append(\n                {\n                    "ident": obs.ident,\n                    "instrument": obs.instrument,\n                    "band": obs.band,\n                    "status": "unknown-band",\n                    "headroom_s": None,\n                }\n            )\n            continue\n        floor_s, ceiling_s = profile["limits"]["exposure"]\n        airmass_ceiling = profile["limits"]["airmass"][1]\n        if obs.exposure_s > ceiling_s:\n            status = "over-exposure"\n        elif obs.exposure_s < floor_s:\n            status = "under-exposure"\n        elif obs.airmass_x100 > airmass_ceiling:\n            status = "over-airmass"\n        else:\n            status = "ok"\n        rows.append(\n            {\n                "ident": obs.ident,\n                "instrument": obs.instrument,\n                "band": obs.band,\n                "status": status,\n                "headroom_s": ceiling_s - obs.exposure_s,\n            }\n        )\n    return rows\n'

import io

PATH = "nocturne/reporting.py"

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if IMPORT_OLD != IMPORT_NEW:
    assert IMPORT_OLD in source, "import line moved"
    source = source.replace(IMPORT_OLD, IMPORT_NEW, 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n\n\n" + BODY)

print("patched " + PATH)
